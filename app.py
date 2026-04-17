from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from typing import Any, Dict, List, Optional, Literal
from agent import run_agent
from tools.crm import get_leads
from tools.communication import send_email_smtp
from utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="AI-Augmented BDR System",
    description="Automate lead generation, SEO analysis, and personalized outreach",
    version="1.0.0",
)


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


class AgentResponse(BaseModel):
    result: str
    status: str = "success"


@app.get("/health")
def health_check() -> Dict[str, Any]:
    return {"status": "ok", "service": "BDR Agent API", "version": "1.0.0"}


@app.post("/run-agent", response_model=AgentResponse)
def run_agent_endpoint(request: RunAgentRequest) -> AgentResponse:
    """Run the BDR agent with a natural language prompt."""
    logger.info("Running agent with prompt: %s", request.prompt)
    try:
        result = run_agent(
            user_message=request.prompt,
            max_iterations=request.max_iterations,
            send_emails=request.send_emails,
        )
        return AgentResponse(result=result)
    except Exception as e:
        logger.error("Agent error: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/leads")
def get_leads_endpoint(
    status: Optional[Literal["new", "contacted", "replied", "booked"]] = Query(
        None, description="Filter by status: new, contacted, replied, booked"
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
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
