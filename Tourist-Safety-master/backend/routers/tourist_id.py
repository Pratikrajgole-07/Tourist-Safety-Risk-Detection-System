import hashlib
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Response

from auth import issue_token, make_qr_base64, verify_token
from database import get_conn
from models import TouristRegister, TouristOut
from blockchain import web3_client

router = APIRouter(prefix="/api", tags=["tourist-id"])


@router.post("/login")
def tourist_login(payload: dict, response: Response):
    """Demo tourist login: registered full name + registered mobile number."""
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()
    if not username or not password:
        raise HTTPException(400, "Enter your registered name and mobile number")

    with get_conn() as conn:
        tourist = conn.execute(
            """SELECT id, name, phone, nationality, itinerary, trip_start, trip_end,
                      emergency_contact_name, emergency_contact_phone
               FROM tourists WHERE lower(trim(name)) = lower(?) AND trim(phone) = ?
               ORDER BY created_at DESC LIMIT 1""",
            (username, password),
        ).fetchone()

    if tourist is None:
        raise HTTPException(401, "Name or registered mobile number is incorrect")

    tourist = dict(tourist)
    trip_end = datetime.fromisoformat(tourist["trip_end"])
    if trip_end.tzinfo is None:
        trip_end = trip_end.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > trip_end.astimezone(timezone.utc):
        raise HTTPException(403, "Your registered trip has ended. Please contact the administrator.")

    trip_start = datetime.fromisoformat(tourist["trip_start"])
    token = issue_token(tourist["id"], trip_start, trip_end)
    max_age = max(60, int((trip_end - datetime.now(trip_end.tzinfo or timezone.utc)).total_seconds()))
    response.set_cookie(
        key="tourist_session", value=token, httponly=True, secure=False,
        samesite="lax", max_age=max_age, path="/",
    )
    return {
        "token": token,
        "id": tourist["id"],
        "name": tourist["name"],
        "phone": tourist["phone"],
        "profile": tourist,
    }


@router.post("/logout")
def tourist_logout(response: Response):
    response.delete_cookie("tourist_session", path="/")
    return {"message": "Logged out"}



def _data_hash(tourist_id: str, payload: TouristRegister) -> str:
    """keccak-style content hash of the record, stored locally and
    (optionally) on-chain. sha256 here rather than actual keccak256
    since this is just for tying the DB row to the chain entry, not
    something Solidity needs to recompute - the contract only ever
    receives this as an opaque bytes32, never recomputes it itself."""
    raw = f"{tourist_id}|{payload.name}|{payload.phone}|{payload.trip_start}|{payload.trip_end}"
    return hashlib.sha256(raw.encode()).hexdigest()


@router.post("/register", response_model=TouristOut)
def register_tourist(payload: TouristRegister):
    if payload.trip_end <= payload.trip_start:
        raise HTTPException(400, "trip_end must be after trip_start")

    tourist_id = str(uuid.uuid4())
    token = issue_token(tourist_id, payload.trip_start, payload.trip_end)
    qr_b64 = make_qr_base64(token)
    data_hash = _data_hash(tourist_id, payload)

    # On-chain issuance is best-effort: if it's not configured, or the
    # RPC call fails (network hiccup, out of testnet gas, whatever), the
    # tourist still gets a valid JWT-backed ID. A chain outage shouldn't
    # be able to block someone from registering.
    onchain_tx_hash = None
    if web3_client.is_configured():
        try:
            onchain_tx_hash = web3_client.issue_onchain(
                tourist_id,
                int(payload.trip_start.timestamp()),
                int(payload.trip_end.timestamp()),
                data_hash,
            )
        except Exception as e:
            print(f"[blockchain] on-chain issuance failed, continuing with JWT-only: {e}")

    with get_conn() as conn:
        conn.execute(
            """INSERT INTO tourists (id, name, phone, nationality, itinerary,
                                      emergency_contact_name, emergency_contact_phone,
                                      dob, id_type, id_number, accommodation, relationship,
                                      tracking, preferred_language, trip_start, trip_end,
                                      created_at, onchain_tx_hash, data_hash)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                tourist_id, payload.name, payload.phone, payload.nationality, payload.itinerary,
                payload.emergency_contact_name, payload.emergency_contact_phone,
                payload.dob, payload.id_type, payload.id_number, payload.accommodation,
                payload.relationship, payload.tracking, payload.preferred_language,
                payload.trip_start.isoformat(), payload.trip_end.isoformat(),
                datetime.utcnow().isoformat(), onchain_tx_hash, data_hash,
            ),
        )

    return TouristOut(
        id=tourist_id,
        name=payload.name,
        phone=payload.phone,
        nationality=payload.nationality,
        itinerary=payload.itinerary,
        trip_start=payload.trip_start,
        trip_end=payload.trip_end,
        token=token,
        qr_code_base64=qr_b64,
        onchain_tx_hash=onchain_tx_hash,
    )


@router.get("/verify/{token}")
def verify_id(token: str):
    """Used by the police dashboard to validate a scanned QR / ID token.

    The JWT check is the fast path and always runs. If blockchain is
    configured, this also cross-checks the chain - the two should agree,
    but the chain is what a checkpoint in a different state would trust
    if it didn't want to rely on this specific backend being up.
    """
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(401, "Invalid or expired ID")

    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM tourists WHERE id = ?", (payload["sub"],)
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Tourist not found")

    result = dict(row)

    onchain_status = None  # None = blockchain not configured, not "unverified"
    if web3_client.is_configured():
        try:
            onchain_status = web3_client.is_valid_onchain(payload["sub"])
        except Exception as e:
            print(f"[blockchain] on-chain verification check failed: {e}")

    result["onchain_verified"] = onchain_status
    return result
