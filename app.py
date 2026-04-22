import threading
import time
import uuid
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from agent import run_agent
from config.settings import settings
from db.jobs import JobStorage
from db.storage import SQLiteStorage
from tools.crm import get_leads
from tools.communication import send_email_smtp
from utils.logger import get_logger

logger = get_logger(__name__)

_jobs = JobStorage(settings.db_file)

app = FastAPI(
    title="AI-Augmented BDR System",
    description="Automate lead generation, SEO analysis, and personalized outreach",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _log_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    duration = round((time.monotonic() - start) * 1000)
    logger.info("%s %s → %d (%dms)", request.method, request.url.path, response.status_code, duration)
    return response


# ── Models ──────────────────────────────────────────────────────────────────

class RunAgentRequest(BaseModel):
    prompt: str
    send_emails: bool = False
    max_iterations: int = Field(default=15, ge=1, le=50)

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("prompt must not be empty or whitespace")
        return v


class SendEmailRequest(BaseModel):
    to_email: str
    subject: str
    body: str


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
def health_check() -> Dict[str, Any]:
    """Deep health check — verifies DB and required config."""
    issues: List[str] = []

    try:
        storage = SQLiteStorage(settings.db_file)
        storage.read("leads")
    except Exception as e:
        issues.append(f"database: {e}")

    if not settings.deepseek_api_key.get_secret_value():
        issues.append("DEEPSEEK_API_KEY not set")

    if issues:
        raise HTTPException(status_code=503, detail={"status": "unhealthy", "issues": issues})

    return {
        "status": "ok",
        "version": "1.0.0",
        "env": settings.app_env,
        "db": settings.db_file,
    }


@app.post("/run-agent", status_code=202)
def run_agent_endpoint(request: RunAgentRequest) -> Dict[str, Any]:
    """
    Start a BDR agent job in the background.
    Returns job_id immediately — poll GET /jobs/{job_id} for status and result.
    """
    job_id = str(uuid.uuid4())
    _jobs.create(job_id, prompt=request.prompt)
    logger.info("Job %s started: %s", job_id, request.prompt[:80])

    def _run() -> None:
        try:
            result = run_agent(
                user_message=request.prompt,
                max_iterations=request.max_iterations,
                send_emails=request.send_emails,
            )
            _jobs.complete(job_id, result)
            logger.info("Job %s completed", job_id)
        except Exception as exc:
            _jobs.fail(job_id, str(exc))
            logger.error("Job %s failed: %s", job_id, exc)

    threading.Thread(target=_run, daemon=True).start()

    return {"job_id": job_id, "status": "running"}


@app.get("/jobs")
def list_jobs(limit: int = Query(default=20, ge=1, le=100)) -> List[Dict[str, Any]]:
    """List recent agent jobs (most recent first)."""
    return _jobs.list_recent(limit=limit)


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> Dict[str, Any]:
    """Get status and result of a specific job."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return job


@app.get("/leads")
def get_leads_endpoint(
    status: Optional[Literal["new", "contacted", "replied", "booked"]] = Query(
        None, description="Filter by status"
    )
) -> List[Dict[str, Any]]:
    """Retrieve all leads, optionally filtered by status."""
    return get_leads(status=status)


@app.post("/send-email")
def send_email_endpoint(request: SendEmailRequest) -> Dict[str, Any]:
    """Send a single email via SMTP."""
    result = send_email_smtp(
        to_email=request.to_email,
        subject=request.subject,
        body=request.body,
    )
    if not result["success"]:
        raise HTTPException(
            status_code=502,
            detail={"error": result.get("error", "SMTP error"), "to_email": request.to_email},
        )
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=True)
