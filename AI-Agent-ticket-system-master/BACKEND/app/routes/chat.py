"""Chat route handlers for user interactions with AI agent."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database.database import get_db
from app.models.ticket import Message, Ticket, TicketStatus, TicketPriority
from app.services.llm_service import llm_service
from app.services.jira_service import get_jira_service
from typing import Optional, AsyncGenerator
import json

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str


class ChatResponse(BaseModel):
    """Response model for non-streaming chat endpoint (kept for /docs)."""
    response: str
    ticket_created: bool = False
    ticket_id: Optional[str] = None
    jira_ticket_id: Optional[str] = None


# ── SSE helpers ────────────────────────────────────────────────────────────────

def sse(event: str, data: str) -> str:
    """Format a single Server-Sent Event frame."""
    # Escape newlines inside data so SSE framing stays intact
    safe_data = data.replace("\n", "\\n")
    return f"event: {event}\ndata: {safe_data}\n\n"


async def stream_chat_response(
    user_message: str,
    db: AsyncSession,
) -> AsyncGenerator[str, None]:
    """
    Core generator that drives the full streaming response.

    SSE event types emitted:
      token  – one text chunk from the LLM (data = raw string)
      ticket – JSON object with ticket metadata (sent after streaming finishes)
      error  – error message string
      done   – empty, signals stream end
    """
    try:
        # ── Step 1: intent analysis (non-streaming, fast) ──────────────────
        needs_ticket, ticket_details = await llm_service.analyze_message_for_ticket(user_message)

        full_response_text = ""

        if needs_ticket and ticket_details:
            # ── Step 2a: create Jira ticket ───────────────────────────────
            jira_service = get_jira_service()
            try:
                jira_ticket = jira_service.create_ticket(
                    title=ticket_details.title or "User Request",
                    description=ticket_details.description or user_message,
                    priority=ticket_details.priority or "medium",
                    category=ticket_details.category,
                )
            except Exception as e:
                yield sse("error", f"Failed to create Jira ticket: {str(e)}")
                yield sse("done", "")
                return

            # ── Step 2b: store ticket in DB ───────────────────────────────
            db_ticket = Ticket(
                jira_ticket_id=jira_ticket["jira_ticket_id"],
                title=jira_ticket["title"],
                description=jira_ticket["description"],
                priority=TicketPriority(jira_ticket["priority"]),
                category=jira_ticket.get("category"),
                status=TicketStatus.PENDING,
            )
            db.add(db_ticket)
            await db.flush()

            # ── Step 2c: stream confirmation text ─────────────────────────
            async for token in llm_service.stream_ticket_confirmation(
                title=jira_ticket["title"],
                priority=jira_ticket["priority"],
                category=jira_ticket.get("category") or "support",
            ):
                full_response_text += token
                yield sse("token", token)

            # ── Step 2d: persist message + commit ─────────────────────────
            db_message = Message(
                user_message=user_message,
                ai_response=full_response_text,
                ticket_id=db_ticket.id,
            )
            db.add(db_message)
            await db.commit()
            await db.refresh(db_ticket)

            # ── Step 2e: emit ticket metadata so frontend can render card ──
            ticket_meta = {
                "ticket_created": True,
                "ticket_id": str(db_ticket.id),
                "jira_ticket_id": jira_ticket["jira_ticket_id"],
                "title": jira_ticket["title"],
                "priority": jira_ticket["priority"],
                "status": db_ticket.status.value,
            }
            yield sse("ticket", json.dumps(ticket_meta))

        else:
            # ── Step 3: normal conversation – stream tokens ───────────────
            async for token in llm_service.stream_conversational_response(user_message):
                full_response_text += token
                yield sse("token", token)

            db_message = Message(
                user_message=user_message,
                ai_response=full_response_text,
            )
            db.add(db_message)
            await db.commit()

        yield sse("done", "")

    except Exception as e:
        yield sse("error", f"An error occurred: {str(e)}")
        yield sse("done", "")


# ── Streaming endpoint ─────────────────────────────────────────────────────────

@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Streaming chat endpoint using Server-Sent Events.

    The client sends a normal POST with JSON body { "message": "..." }.
    The response is a text/event-stream with three event types:
      - token  : one LLM text chunk
      - ticket : JSON metadata when a ticket was created
      - error  : error string
      - done   : stream finished
    """
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    return StreamingResponse(
        stream_chat_response(request.message.strip(), db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disables nginx buffering
        },
    )


# ── Non-streaming endpoint (kept for API docs / backwards compat) ─────────────

@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    """Non-streaming chat endpoint – collects the full response then returns it."""
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    user_message = request.message.strip()

    try:
        needs_ticket, ticket_details, ai_response = await llm_service.analyze_message(user_message)

        if needs_ticket and ticket_details:
            jira_service = get_jira_service()
            try:
                jira_ticket = jira_service.create_ticket(
                    title=ticket_details.title or "User Request",
                    description=ticket_details.description or user_message,
                    priority=ticket_details.priority or "medium",
                    category=ticket_details.category,
                )
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to create Jira ticket: {str(e)}")

            db_ticket = Ticket(
                jira_ticket_id=jira_ticket["jira_ticket_id"],
                title=jira_ticket["title"],
                description=jira_ticket["description"],
                priority=TicketPriority(jira_ticket["priority"]),
                category=jira_ticket.get("category"),
                status=TicketStatus.PENDING,
            )
            db.add(db_ticket)
            await db.flush()

            db_message = Message(
                user_message=user_message,
                ai_response=ai_response,
                ticket_id=db_ticket.id,
            )
            db.add(db_message)
            await db.commit()
            await db.refresh(db_ticket)

            final_response = (
                f"{ai_response}\n\nTicket ID: {db_ticket.id}\n"
                f"Jira Ticket: {jira_ticket['jira_ticket_id']}\n"
                f"Status: {db_ticket.status.value}"
            )
            return ChatResponse(
                response=final_response,
                ticket_created=True,
                ticket_id=str(db_ticket.id),
                jira_ticket_id=jira_ticket["jira_ticket_id"],
            )

        else:
            db_message = Message(user_message=user_message, ai_response=ai_response)
            db.add(db_message)
            await db.commit()
            return ChatResponse(response=ai_response, ticket_created=False)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


# ── Chat history ───────────────────────────────────────────────────────────────

@router.get("/history")
async def get_chat_history(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve recent chat history ordered oldest-first for display.

    Args:
        limit: Maximum number of messages to return (default: 50)
    """
    stmt = (
        select(Message)
        .order_by(Message.created_at.asc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    messages = result.scalars().all()

    return [
        {
            "id": msg.id,
            "user_message": msg.user_message,
            "ai_response": msg.ai_response,
            "created_at": msg.created_at.isoformat(),
            "ticket_id": msg.ticket_id,
        }
        for msg in messages
    ]
