"""Business logic helpers for ticket management and dashboard analytics."""

from collections import Counter

from sqlalchemy.orm import Session, joinedload

from app.models import ChatSession, Ticket, TicketComment, User
from app.schemas import (
    AdminDashboardResponse,
    BreakdownItem,
    EmployeeDashboardResponse,
    TicketCommentResponse,
    TicketDetailResponse,
    TicketSummaryResponse,
)

PRIORITY_ORDER = ["Critical", "High", "Medium", "Low"]


def generate_ticket_number(db: Session) -> str:
    """Generate a human-friendly sequential ticket ID like NXD-1001."""
    last_ticket = db.query(Ticket).order_by(Ticket.id.desc()).first()
    next_number = 1001 if last_ticket is None else 1000 + last_ticket.id + 1
    candidate = f"NXD-{next_number}"
    # Defensive uniqueness check in case rows were deleted.
    while db.query(Ticket).filter(Ticket.ticket_number == candidate).first() is not None:
        next_number += 1
        candidate = f"NXD-{next_number}"
    return candidate


def serialize_ticket_summary(ticket: Ticket) -> TicketSummaryResponse:
    """Convert a Ticket ORM instance to a flat, frontend-friendly Pydantic response."""
    return TicketSummaryResponse(
        id=ticket.id,
        ticket_number=ticket.ticket_number,
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status=ticket.status,
        resolution_note=ticket.resolution_note,
        user_id=ticket.user_id,
        creator_name=ticket.creator.full_name if ticket.creator else "Unknown User",
        creator_email=ticket.creator.email if ticket.creator else "",
        creator_department=ticket.creator.department if ticket.creator else "",
        assigned_to_id=ticket.assigned_to_id,
        assignee_name=ticket.assignee.full_name if ticket.assignee else None,
        chat_session_id=ticket.chat_session_id,
        comment_count=len(ticket.comments) if ticket.comments is not None else 0,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


def serialize_comment(comment: TicketComment) -> TicketCommentResponse:
    """Convert a TicketComment ORM instance to TicketCommentResponse."""
    return TicketCommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        user_id=comment.user_id,
        author_name=comment.author.full_name if comment.author else "Unknown User",
        author_role=comment.author.role if comment.author else "employee",
        content=comment.content,
        is_internal=comment.is_internal,
        created_at=comment.created_at,
    )


def serialize_ticket_detail(ticket: Ticket, include_internal: bool = False) -> TicketDetailResponse:
    """Convert a Ticket ORM instance including comments (filtering internal notes for employees)."""
    summary = serialize_ticket_summary(ticket)
    visible_comments = [
        serialize_comment(c)
        for c in ticket.comments
        if include_internal or not c.is_internal
    ]
    return TicketDetailResponse(
        **summary.model_dump(),
        comments=visible_comments,
    )


def build_employee_dashboard(db: Session, user: User) -> EmployeeDashboardResponse:
    """Compute personal KPIs and recent tickets for an employee."""
    tickets = (
        db.query(Ticket)
        .options(joinedload(Ticket.creator), joinedload(Ticket.assignee), joinedload(Ticket.comments))
        .filter(Ticket.user_id == user.id)
        .order_by(Ticket.created_at.desc())
        .all()
    )

    chat_count = db.query(ChatSession).filter(ChatSession.user_id == user.id).count()

    return EmployeeDashboardResponse(
        total_tickets=len(tickets),
        open_tickets=sum(1 for t in tickets if t.status == "Open"),
        in_progress_tickets=sum(1 for t in tickets if t.status == "In Progress"),
        resolved_tickets=sum(1 for t in tickets if t.status in ("Resolved", "Closed")),
        chat_sessions=chat_count,
        recent_tickets=[serialize_ticket_summary(t) for t in tickets[:5]],
    )


def build_admin_dashboard(db: Session) -> AdminDashboardResponse:
    """Compute organization-wide support analytics for the admin dashboard."""
    tickets = (
        db.query(Ticket)
        .options(joinedload(Ticket.creator), joinedload(Ticket.assignee), joinedload(Ticket.comments))
        .order_by(Ticket.created_at.desc())
        .all()
    )
    total_tickets = len(tickets)
    open_tickets = sum(1 for t in tickets if t.status == "Open")
    in_progress_tickets = sum(1 for t in tickets if t.status == "In Progress")
    resolved_tickets = sum(1 for t in tickets if t.status == "Resolved")
    closed_tickets = sum(1 for t in tickets if t.status == "Closed")
    critical_tickets = sum(
        1 for t in tickets if t.priority == "Critical" and t.status in ("Open", "In Progress")
    )

    done_count = resolved_tickets + closed_tickets
    resolution_rate = round((done_count / total_tickets) * 100, 1) if total_tickets else 0.0

    category_counts = Counter(t.category for t in tickets)
    tickets_by_category = [
        BreakdownItem(label=label, count=count)
        for label, count in category_counts.most_common()
    ]

    priority_counts = Counter(t.priority for t in tickets)
    tickets_by_priority = [
        BreakdownItem(label=prio, count=priority_counts.get(prio, 0))
        for prio in PRIORITY_ORDER
    ]

    total_users = db.query(User).count()
    total_chat_sessions = db.query(ChatSession).count()

    return AdminDashboardResponse(
        total_tickets=total_tickets,
        open_tickets=open_tickets,
        in_progress_tickets=in_progress_tickets,
        resolved_tickets=resolved_tickets,
        closed_tickets=closed_tickets,
        critical_tickets=critical_tickets,
        total_users=total_users,
        total_chat_sessions=total_chat_sessions,
        resolution_rate=resolution_rate,
        tickets_by_category=tickets_by_category,
        tickets_by_priority=tickets_by_priority,
        recent_tickets=[serialize_ticket_summary(t) for t in tickets[:6]],
    )
