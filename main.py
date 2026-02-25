"""
AG2 Async Workflow Server — Generic FastAPI bridge for AutoGen Studio workflows.

Accepts workflow run requests, dispatches them asynchronously to AutoGen Studio,
and returns ticket IDs for polling status/results.
"""

import os
import uuid
import asyncio
from enum import Enum
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="AG2 Async Workflow Server")

STUDIO_URL = os.getenv("AUTOGEN_STUDIO_URL", "http://autogen-studio:8081")

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class RunRequest(BaseModel):
    workflow_id: str
    message: str


class TicketStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class Ticket(BaseModel):
    ticket_id: str
    status: TicketStatus
    result: Optional[str] = None
    error: Optional[str] = None


# In-memory ticket store
tickets: dict[str, Ticket] = {}

# ---------------------------------------------------------------------------
# Background runner
# ---------------------------------------------------------------------------

async def _run_workflow(ticket_id: str, workflow_id: str, message: str) -> None:
    """Call AutoGen Studio API and update the ticket with the result."""
    ticket = tickets[ticket_id]
    ticket.status = TicketStatus.running

    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(
                f"{STUDIO_URL}/api/runs",
                json={
                    "workflow_id": workflow_id,
                    "message": message,
                },
            )
            resp.raise_for_status()
            data = resp.json()

        ticket.result = data.get("result", str(data))
        ticket.status = TicketStatus.completed
    except Exception as exc:
        ticket.error = str(exc)
        ticket.status = TicketStatus.failed

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/workflow/run")
async def workflow_run(req: RunRequest) -> dict:
    """Submit a workflow run request. Returns a ticket_id for polling."""
    ticket_id = uuid.uuid4().hex
    tickets[ticket_id] = Ticket(ticket_id=ticket_id, status=TicketStatus.pending)
    asyncio.create_task(_run_workflow(ticket_id, req.workflow_id, req.message))
    return {"ticket_id": ticket_id}


@app.get("/workflow/status/{ticket_id}")
async def workflow_status(ticket_id: str) -> Ticket:
    """Poll the status (and eventual result) of a workflow run."""
    ticket = tickets.get(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
