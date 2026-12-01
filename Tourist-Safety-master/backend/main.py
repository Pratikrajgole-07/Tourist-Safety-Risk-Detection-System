from pathlib import Path
from dotenv import load_dotenv

# Load backend/.env BEFORE importing routers
load_dotenv(Path(__file__).resolve().parent / ".env")

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import init_db
from auth import verify_token
from routers import tourist_id, geofence, anomaly, sos, dashboard, auth as auth_router, zones as zones_router, reports, translator

app = FastAPI(
    title="Tourist Safety System",
    description="Digital ID issuance, geo-fencing, anomaly checks, SOS dispatch, and the police dashboard API for SIH25002.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_tourist_login(request: Request, call_next):
    path = request.url.path
    if path == "/":
        # Relative redirect: always stays on the same host (localhost).
        return RedirectResponse(url="/login.html", status_code=302)

    # Login and first-time registration remain reachable without a session.
    # The control-room page keeps its own officer login screen.
    public_pages = {"/login.html", "/form.html", "/dbpolice.html"}
    if path.lower().endswith(".html") and path not in public_pages:
        token = request.cookies.get("tourist_session")
        if not token or verify_token(token) is None:
            return RedirectResponse(url="/login.html", status_code=302)

    return await call_next(request)

app.include_router(tourist_id.router)
app.include_router(geofence.router)
app.include_router(anomaly.router)
app.include_router(sos.router)
app.include_router(dashboard.router)
app.include_router(auth_router.router)
app.include_router(zones_router.router)
app.include_router(reports.router)
app.include_router(translator.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Serves the existing frontend pages directly from FastAPI so the whole
# thing runs with one command during a demo.
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

