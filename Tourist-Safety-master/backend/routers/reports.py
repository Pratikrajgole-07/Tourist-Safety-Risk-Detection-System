from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth import verify_token

from database import get_conn
from deps import get_current_officer
from models import IncidentReportIn

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("")
def submit_report(payload: IncidentReportIn):
    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO incident_reports
               (tourist_id, reporter_name, reporter_phone, category, description, lat, lng, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                payload.tourist_id, payload.reporter_name, payload.reporter_phone,
                payload.category, payload.description, payload.lat, payload.lng, now,
            ),
        )
    return {"id": cur.lastrowid, "status": "received"}



_bearer = HTTPBearer(auto_error=False)

@router.get("/mine")
def my_reports(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    if creds is None:
        raise HTTPException(401, "Tourist authentication required")
    payload = verify_token(creds.credentials)
    if payload is None:
        raise HTTPException(401, "Invalid or expired Tourist ID")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM incident_reports WHERE tourist_id = ? ORDER BY created_at DESC LIMIT 50",
            (payload["sub"],)
        ).fetchall()
    return [dict(r) for r in rows]

@router.get("", dependencies=[Depends(get_current_officer)])
def list_reports(status: str | None = None, limit: int = 50):
    query = "SELECT * FROM incident_reports"
    params: list = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]
