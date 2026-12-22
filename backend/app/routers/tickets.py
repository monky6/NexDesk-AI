"""Support ticket CRUD and comment endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ChatSession, Ticket, TicketComment, User, utc_now
from app.schemas import (
    TicketCommentCreateRequest,
    TicketCommentResponse,
    TicketCreateRequest,
    TicketDetailResponse,
    TicketSummaryResponse,
    TicketUpdateRequest,
)
from app.services.ticket_service import (
    generate_ticket_number,
    serialize_comment,
    serialize_ticket_detail,
    serialize_ticket_summary,
)

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


def _load_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = (
        db.query(Ticket)
        .options(
            joinedload(Ticket.creator),
            joinedload(Ticket.assignee),
            joinedload(Ticket.comments).joinedload(TicketComment.author),
        )
        .filter(Ticket.id == ticket_id)
        .first()
    )
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    return ticket


@router.get("", response_model=list[TicketSummaryResponse])
def list_tickets(
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TicketSummaryResponse]:
    """List tickets. Employees see only their own; admins see all tickets."""
    query = db.query(Ticket).options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assignee),
        joinedload(Ticket.comments),
    )

    if current_user.role != "admin":
        query = query.filter(Ticket.user_id == current_user.id)

    if status_filter and status_filter != "All":
        query = query.filter(Ticket.status == status_filter)
    if category and category != "All":
        query = query.filter(Ticket.category == category)
    if priority and priority != "All":
        query = query.filter(Ticket.priority == priority)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Ticket.title.ilike(term),
                Ticket.description.ilike(term),
                Ticket.ticket_number.ilike(term),
            )
        )

    tickets = query.order_by(Ticket.created_at.desc()).all()
    return [serialize_ticket_summary(t) for t in tickets]


@router.post("", response_model=TicketDetailResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    """Create a new IT support ticket (optionally linked to an AI chat session)."""
    if payload.chat_session_id is not None:
        chat = db.query(ChatSession).filter(ChatSession.id == payload.chat_session_id).first()
        if chat is None or (chat.user_id != current_user.id and current_user.role != "admin"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Referenced chat session does not exist or is inaccessible.",
            )

    ticket = Ticket(
        ticket_number=generate_ticket_number(db),
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category,
        priority=payload.priority,
        status="Open",
        user_id=current_user.id,
        chat_session_id=payload.chat_session_id,
    )
    db.add(ticket)
    db.commit()

    created = _load_ticket_or_404(db, ticket.id)
    return serialize_ticket_detail(created, include_internal=current_user.role == "admin")


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    """Retrieve a single ticket with its comment history."""
    ticket = _load_ticket_or_404(db, ticket_id)
    if ticket.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this ticket.",
        )

    return serialize_ticket_detail(ticket, include_internal=current_user.role == "admin")


@router.patch("/{ticket_id}", response_model=TicketDetailResponse)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    """Update a ticket.

    - Admins can update status, priority, assignee, resolution notes, and metadata.
    - Employees can edit title/description on their own Open tickets or close them.
    """
    ticket = _load_ticket_or_404(db, ticket_id)
    is_admin = current_user.role == "admin"

    if not is_admin and ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this ticket.",
        )

    updates = payload.model_dump(exclude_unset=True)

    if not is_admin:
        restricted_fields = {"priority", "assigned_to_id", "resolution_note"}
        if any(field in updates for field in restricted_fields):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can change priority, assignee, or resolution note.",
            )
        if "status" in updates and updates["status"] != "Closed":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employees can only mark their own ticket as Closed.",
            )

    if "assigned_to_id" in updates and updates["assigned_to_id"] is not None:
        assignee = db.query(User).filter(User.id == updates["assigned_to_id"]).first()
        if assignee is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user does not exist.",
            )

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(ticket, field, value)

    ticket.updated_at = utc_now()
    db.commit()

    refreshed = _load_ticket_or_404(db, ticket.id)
    return serialize_ticket_detail(refreshed, include_internal=is_admin)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete a ticket (owner or administrator)."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    if ticket.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this ticket.",
        )

    db.delete(ticket)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{ticket_id}/comments",
    response_model=TicketCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(
    ticket_id: int,
    payload: TicketCommentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TicketCommentResponse:
    """Post a follow-up comment on a ticket."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

    is_admin = current_user.role == "admin"
    if not is_admin and ticket.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to comment on this ticket.",
        )

    comment = TicketComment(
        ticket_id=ticket.id,
        user_id=current_user.id,
        content=payload.content.strip(),
        is_internal=payload.is_internal if is_admin else False,
    )
    ticket.updated_at = utc_now()
    db.add(comment)
    db.commit()

    saved = (
        db.query(TicketComment)
        .options(joinedload(TicketComment.author))
        .filter(TicketComment.id == comment.id)
        .first()
    )
    return serialize_comment(saved)
