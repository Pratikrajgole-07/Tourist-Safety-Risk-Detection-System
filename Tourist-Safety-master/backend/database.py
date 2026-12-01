
"""
SQLite database setup for the Tourist Safety System.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "tourist_safety.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tourists (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    nationality TEXT,
    itinerary TEXT,
    emergency_contact_name TEXT,
    emergency_contact_phone TEXT,
    trip_start TEXT NOT NULL,
    trip_end TEXT NOT NULL,
    created_at TEXT NOT NULL,
    onchain_tx_hash TEXT,
    data_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT NOT NULL REFERENCES tourists(id),
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT NOT NULL REFERENCES tourists(id),
    alert_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    lat REAL,
    lng REAL,
    created_at TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_locations_tourist
ON locations(tourist_id);

CREATE INDEX IF NOT EXISTS idx_alerts_tourist
ON alerts(tourist_id);

CREATE TABLE IF NOT EXISTS risk_zones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    radius_m REAL NOT NULL,
    risk_level TEXT NOT NULL DEFAULT 'medium',
    sms_guidance TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS officers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    badge_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incident_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT REFERENCES tourists(id),
    reporter_name TEXT,
    reporter_phone TEXT,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    lat REAL,
    lng REAL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS android_sms_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    sent_at TEXT,
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_android_sms_status
ON android_sms_queue(status);

-- NEW: Geofence visitor history
CREATE TABLE IF NOT EXISTS geofence_visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT NOT NULL REFERENCES tourists(id),
    zone_name TEXT NOT NULL,
    entry_time TEXT NOT NULL,
    exit_time TEXT,
    entry_lat REAL,
    entry_lng REAL,
    exit_lat REAL,
    exit_lng REAL
);

CREATE INDEX IF NOT EXISTS idx_geofence_visits_zone
ON geofence_visits(zone_name);

CREATE INDEX IF NOT EXISTS idx_geofence_visits_tourist
ON geofence_visits(tourist_id);

CREATE UNIQUE INDEX IF NOT EXISTS idx_active_geofence_visit
ON geofence_visits(tourist_id)
WHERE exit_time IS NULL;
"""


def _seed_default_zones(conn):
    existing = conn.execute(
        "SELECT COUNT(*) AS c FROM risk_zones"
    ).fetchone()["c"]

    if existing > 0:
        return

    from datetime import datetime

    now = datetime.utcnow().isoformat()

    default_zones = [
        (
            "Charminar Old City",
            17.3616,
            78.4747,
            400,
            "high",
            "SAFETY ALERT: Stay with your group, keep valuables safe "
            "and avoid isolated lanes after dark."
        ),
        (
            "Golconda Fort Outskirts",
            17.3753,
            78.4019,
            500,
            "high",
            "SAFETY ALERT: Stay on marked paths and avoid poorly "
            "lit areas after sunset."
        ),
        (
            "Hitech City Late-Night Zone",
            17.4435,
            78.3772,
            600,
            "medium",
            "SAFETY NOTICE: Prefer well-lit roads and registered "
            "transport after 10 PM."
        ),
    ]

    conn.executemany(
        """
        INSERT INTO risk_zones
        (name, lat, lng, radius_m, risk_level, sms_guidance, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [(*zone, now) for zone in default_zones],
    )


def _seed_default_officer(conn):
    existing = conn.execute(
        "SELECT COUNT(*) AS c FROM officers"
    ).fetchone()["c"]

    if existing > 0:
        return

    from datetime import datetime
    from auth import hash_password

    conn.execute(
        """
        INSERT INTO officers
        (badge_id, name, password_hash, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (
            "ADMIN001",
            "Demo Officer",
            hash_password("ChangeMe123!"),
            datetime.utcnow().isoformat(),
        ),
    )

    print("[seed] Demo officer created: ADMIN001")


def _migrate_tourist_columns(conn):
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(tourists)"
        ).fetchall()
    }

    additions = {
        "dob": "TEXT",
        "id_type": "TEXT",
        "id_number": "TEXT",
        "accommodation": "TEXT",
        "relationship": "TEXT",
        "tracking": "TEXT",
        "preferred_language": "TEXT",
    }

    for name, sql_type in additions.items():
        if name not in columns:
            conn.execute(
                f"ALTER TABLE tourists ADD COLUMN {name} {sql_type}"
            )


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        _migrate_tourist_columns(conn)
        _seed_default_zones(conn)
        _seed_default_officer(conn)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
