"""Ticket route handlers for checking ticket status."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database.database import get_db
from app.models.ticket import Ticket, TicketStatus
from app.services.jira_service import get_jira_service
from app.services.llm_service import llm_service
from typing import Optional

router = APIRouter(prefix="/ticket", tags=["ticket"])


class TicketStatusResponse(BaseModel):
    """Response model for ticket status."""
    ticket_id: int
    jira_ticket_id: str
    title: str
    description: str
    priority: str
    category: Optional[str]
    status: str
    created_at: str
    updated_at: str
    ai_response: str


class TicketListResponse(BaseModel):
    """Response model for ticket list."""
    ticket_id: int
    jira_ticket_id: str
    title: str
    status: str
    priority: str
    created_at: str


@router.get("/{ticket_id}", response_model=TicketStatusResponse)
async def get_ticket_status(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
) -> TicketStatusResponse:
    """
    Get the current status of a ticket.
    
    Flow:
    1. Fetch ticket from local database
    2. Query Jira for latest status
    3. Update local database if status changed
    4. Generate AI response based on status
    5. Return ticket details with AI message
    """
    # Fetch ticket from database
    stmt = select(Ticket).where(Ticket.id == ticket_id)
    result = await db.execute(stmt)
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    
    # Fetch latest status from Jira
    jira_service = get_jira_service()
    
    try:
        jira_status = jira_service.get_ticket_status(ticket.jira_ticket_id)
        
        # Update local database if status changed
        if jira_status != ticket.status.value:
            ticket.status = TicketStatus(jira_status)
            await db.commit()
            await db.refresh(ticket)
    
    except Exception as e:
        # If Jira fetch fails, use cached status from database
        print(f"Warning: Failed to fetch Jira status: {str(e)}")
        jira_status = ticket.status.value
    
    # Generate AI response based on status
    ai_response = await llm_service.generate_status_response(
        status=ticket.status.value,
        ticket_id=ticket.jira_ticket_id
    )
    
    return TicketStatusResponse(
        ticket_id=ticket.id,
        jira_ticket_id=ticket.jira_ticket_id,
        title=ticket.title,
        description=ticket.description,
        priority=ticket.priority.value,
        category=ticket.category,
        status=ticket.status.value,
        created_at=ticket.created_at.isoformat(),
        updated_at=ticket.updated_at.isoformat(),
        ai_response=ai_response,
    )


@router.get("", response_model=list[TicketListResponse])
async def list_tickets(
    status: Optional[str] = None,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
) -> list[TicketListResponse]:
    """
    List all tickets with optional status filter.
    
    Args:
        status: Filter by status (pending, approved, rejected)
        limit: Maximum number of tickets to return (default: 20)
    """
    stmt = select(Ticket).order_by(Ticket.created_at.desc()).limit(limit)
    
    if status:
        try:
            status_enum = TicketStatus(status.lower())
            stmt = stmt.where(Ticket.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: pending, approved, rejected"
            )
    
    result = await db.execute(stmt)
    tickets = result.scalars().all()
    
    return [
        TicketListResponse(
            ticket_id=ticket.id,
            jira_ticket_id=ticket.jira_ticket_id,
            title=ticket.title,
            status=ticket.status.value,
            priority=ticket.priority.value,
            created_at=ticket.created_at.isoformat(),
        )
        for ticket in tickets
    ]


@router.put("/{ticket_id}/refresh")
async def refresh_ticket_status(
    ticket_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Manually refresh ticket status from Jira.
    
    Useful for forcing a sync when manager has just updated the ticket.
    """
    # Fetch ticket from database
    stmt = select(Ticket).where(Ticket.id == ticket_id)
    result = await db.execute(stmt)
    ticket = result.scalar_one_or_none()
    
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    
    # Fetch latest status from Jira
    jira_service = get_jira_service()
    
    try:
        jira_details = jira_service.get_ticket_details(ticket.jira_ticket_id)
        
        # Update ticket with latest info
        old_status = ticket.status.value
        ticket.status = TicketStatus(jira_details["status"])
        
        await db.commit()
        await db.refresh(ticket)
        
        return {
            "success": True,
            "ticket_id": ticket.id,
            "jira_ticket_id": ticket.jira_ticket_id,
            "old_status": old_status,
            "new_status": ticket.status.value,
            "message": "Ticket status refreshed successfully"
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to refresh ticket status: {str(e)}"
        )
