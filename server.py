from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import subprocess
import threading
import logging
import os
from dotenv import load_dotenv
load_dotenv()

JUNIE_API_KEY = os.getenv("JUNIE_API_KEY")
REPO_PATH = os.getenv("REPO_PATH")
LOG_FILE = os.getenv("LOG_FILE")

# ── Logging setup ──────────────────────────────────────────
log_dir = os.path.dirname(LOG_FILE)
if log_dir:
    os.makedirs(log_dir, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()   # also prints to terminal
    ]
)
log = logging.getLogger(__name__)

app = FastAPI()


# ── Agent runner ───────────────────────────────────────────
def run_junie(
    ticket_id: str,
    summary: str,
    description: str,
    acceptance_criteria: str,
    implementation_notes: str,
    fix_version: str
    ):
    """Invoke Junie CLI with the ticket context. Runs in a background thread."""
    log.info(f"[{ticket_id}] Junie agent starting")

    prompt = f"""
You are a software developer. A JIRA task has been assigned to you.

Ticket ID: {ticket_id}
Title: {summary}
Description:
{description}
Acceptance Criteria: {acceptance_criteria}
Implementation Notes: {implementation_notes}
Fix Version: {fix_version}

Follow the instructions in AGENTS.md and WORKFLOW.md to complete this task.
"""

    try:
        result = subprocess.run(
            ["junie", f"--auth={JUNIE_API_KEY}", "--brave", prompt],
            cwd=REPO_PATH,
            capture_output=True,
            text=True,
            timeout=600   # 10 minute timeout per task
        )
        if result.returncode == 0:
            log.info(f"[{ticket_id}] Junie completed successfully")
            log.info(f"[{ticket_id}] stdout: {result.stdout[-2000:]}")
        else:
            log.error(f"[{ticket_id}] Junie exited with code {result.returncode}")
            log.error(f"[{ticket_id}] stderr: {result.stderr[-2000:]}")
    except subprocess.TimeoutExpired:
        log.error(f"[{ticket_id}] Junie timed out after 10 minutes")
    except Exception as e:
        log.error(f"[{ticket_id}] Unexpected error: {e}")


# ── Webhook endpoint ───────────────────────────────────────
@app.post("/webhook")
async def jira_webhook(request: Request):
    """
    Accepts a JIRA-shaped webhook payload.
    In Phase 1, fire this from Postman to simulate a JIRA event.
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    # Extract fields from JIRA webhook shape
    try:
        issue   = payload["issue"]
        fields  = issue["fields"]
        ticket_id   = issue.get("key", "UNKNOWN-0")
        summary     = fields.get("summary", "No summary provided")
        description = fields.get("description", "No description provided")
    except KeyError as e:
        raise HTTPException(status_code=422, detail=f"Missing field: {e}")

    log.info(f"Webhook received: [{ticket_id}] {summary}")

    # Fire agent in a background thread so webhook returns immediately
    thread = threading.Thread(
        target=run_junie,
        args=(ticket_id, summary, description),
        daemon=True
    )
    thread.start()

    return JSONResponse(content={
        "status": "accepted",
        "ticket": ticket_id,
        "message": "Junie agent started"
    })


# ── Health check ────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "repo_path": REPO_PATH, "repo_exists": os.path.isdir(REPO_PATH)}
