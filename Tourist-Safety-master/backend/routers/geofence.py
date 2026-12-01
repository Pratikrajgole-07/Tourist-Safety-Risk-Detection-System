
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

from database import get_conn
from models import LocationPing, GeofenceResult
from zones import check_zone
from sms import send_sms

router = APIRouter(prefix="/api", tags=["geofence"])


@router.post("/location/ping", response_model=GeofenceResult)
def location_ping(payload: LocationPing):

    with get_conn() as conn:

        tourist = conn.execute(
            "SELECT id, name, phone FROM tourists WHERE id = ?",
            (payload.tourist_id,)
        ).fetchone()

        if tourist is None:
            raise HTTPException(404, "Unknown tourist_id")

        now = datetime.utcnow().isoformat()

        # Save GPS location
        conn.execute(
            """
            INSERT INTO locations
            (tourist_id, lat, lng, recorded_at)
            VALUES (?, ?, ?, ?)
            """,
            (payload.tourist_id, payload.lat, payload.lng, now)
        )

        # Detect current zone
        zone = check_zone(payload.lat, payload.lng)

        current_zone_name = zone.name if zone else None

        # Find existing active visit
        active_visit = conn.execute(
            """
            SELECT id, zone_name
            FROM geofence_visits
            WHERE tourist_id = ? AND exit_time IS NULL
            """,
            (payload.tourist_id,)
        ).fetchone()

        entered_new_zone = False

        # Tourist has left the previous zone or entered another zone
        if active_visit and active_visit["zone_name"] != current_zone_name:

            conn.execute(
                """
                UPDATE geofence_visits
                SET exit_time = ?,
                    exit_lat = ?,
                    exit_lng = ?
                WHERE id = ?
                """,
                (
                    now,
                    payload.lat,
                    payload.lng,
                    active_visit["id"]
                )
            )

            active_visit = None

        # Tourist has entered a new zone
        if current_zone_name and active_visit is None:

            conn.execute(
                """
                INSERT INTO geofence_visits
                (
                    tourist_id,
                    zone_name,
                    entry_time,
                    entry_lat,
                    entry_lng
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.tourist_id,
                    current_zone_name,
                    now,
                    payload.lat,
                    payload.lng
                )
            )

            entered_new_zone = True

        alert_created = False
        sms_status = None

        # Alert and SMS only on a new zone entry
        if zone is not None and entered_new_zone:

            conn.execute(
                """
                INSERT INTO alerts
                (tourist_id, alert_type, reason, lat, lng, created_at)
                VALUES (?, 'geofence', ?, ?, ?, ?)
                """,
                (
                    payload.tourist_id,
                    f"Entered {zone.risk_level}-risk zone: {zone.name}",
                    payload.lat,
                    payload.lng,
                    now
                )
            )

            alert_created = True

            sms_status = send_sms(
                tourist["phone"],
                zone.sms_guidance
            )

    return GeofenceResult(
        inside_risk_zone=zone is not None,
        zone_name=zone.name if zone else None,
        risk_level=zone.risk_level if zone else None,
        alert_created=alert_created,
        sms_guidance=zone.sms_guidance if zone else None,
        sms_status=sms_status
    )


# ==========================================
# VISITOR SUMMARY API
# ==========================================

@router.get("/geofence/visitor-summary")
def visitor_summary():

    with get_conn() as conn:

        rows = conn.execute(
            """
            SELECT
                zone_name,
                COUNT(*) AS total_visits,
                COUNT(DISTINCT tourist_id) AS unique_tourists
            FROM geofence_visits
            GROUP BY zone_name
            ORDER BY unique_tourists DESC
            """
        ).fetchall()

        total_visitors = conn.execute(
            """
            SELECT COUNT(DISTINCT tourist_id) AS total
            FROM geofence_visits
            """
        ).fetchone()["total"]

        total_visits = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM geofence_visits
            """
        ).fetchone()["total"]

    return {
        "total_unique_tourists": total_visitors,
        "total_visits": total_visits,
        "zones": [dict(row) for row in rows]
    }


# ==========================================
# VISITOR DETAILS API
# ==========================================

@router.get("/geofence/visitors")
def get_geofence_visitors(
    zone_name: str | None = Query(default=None),
):

    with get_conn() as conn:

        if zone_name:

            rows = conn.execute(
                """
                SELECT
                    gv.id AS visit_id,
                    t.name AS tourist_name,
                    t.id AS tourist_id,
                    t.phone AS tourist_phone,
                    t.nationality,
                    gv.zone_name,
                    gv.entry_time,
                    gv.exit_time,
                    gv.entry_lat,
                    gv.entry_lng,
                    gv.exit_lat,
                    gv.exit_lng
                FROM geofence_visits gv
                JOIN tourists t ON t.id = gv.tourist_id
                WHERE gv.zone_name = ?
                ORDER BY gv.entry_time DESC
                """,
                (zone_name,)
            ).fetchall()

        else:

            rows = conn.execute(
                """
                SELECT
                    gv.id AS visit_id,
                    t.name AS tourist_name,
                    t.id AS tourist_id,
                    t.phone AS tourist_phone,
                    t.nationality,
                    gv.zone_name,
                    gv.entry_time,
                    gv.exit_time,
                    gv.entry_lat,
                    gv.entry_lng,
                    gv.exit_lat,
                    gv.exit_lng
                FROM geofence_visits gv
                JOIN tourists t ON t.id = gv.tourist_id
                ORDER BY gv.entry_time DESC
                """
            ).fetchall()

    return {
        "total_records": len(rows),
        "visitors": [dict(row) for row in rows]
    }
