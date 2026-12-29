from pathlib import Path
import time
from typing import List

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from config import settings

app = FastAPI(
    title="PDS Mock Incident API",
    version=settings.app_version,
    description="Sample FastAPI microservice for the Azure DevOps + GitOps reference pipeline.",
)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    severity: str = Field(..., pattern="^(low|medium|high|critical)$")
    description: str = Field("", max_length=500)


class Incident(IncidentCreate):
    id: int
    status: str = "open"


# In-memory mock store for demonstration purposes only
_INCIDENTS: List[Incident] = [
    Incident(
        id=1,
        title="Mock dispatch latency spike",
        severity="medium",
        description="Seeded sample record for pipeline verification.",
        status="open",
    )
]
_NEXT_ID = 2


@app.middleware("http")
async def prometheus_middleware(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    endpoint = request.url.path
    REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
    REQUEST_LATENCY.labels(request.method, endpoint).observe(elapsed)
    return response


STATIC_DIR = Path(__file__).parent / "static"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["ops"])
def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }


@app.get("/ready", tags=["ops"])
def ready():
    return {"status": "ready"}


@app.get("/metrics", tags=["ops"])
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/incidents", response_model=List[Incident], tags=["incidents"])
def list_incidents():
    return _INCIDENTS


@app.get("/api/v1/incidents/{incident_id}", response_model=Incident, tags=["incidents"])
def get_incident(incident_id: int):
    for incident in _INCIDENTS:
        if incident.id == incident_id:
            return incident
    raise HTTPException(status_code=404, detail="Incident not found")


@app.post("/api/v1/incidents", response_model=Incident, status_code=201, tags=["incidents"])
def create_incident(payload: IncidentCreate):
    global _NEXT_ID
    incident = Incident(
        id=_NEXT_ID,
        title=payload.title,
        severity=payload.severity,
        description=payload.description,
        status="open",
    )
    _NEXT_ID += 1
    _INCIDENTS.append(incident)
    return incident
