"""Administrator-only dashboard, analytics, and user management endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_admin
from app.models import User
from app.schemas import AdminDashboardResponse, UserWithStatsResponse
from app.services.ticket_service import build_admin_dashboard

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/dashboard", response_model=AdminDashboardResponse)
def admin_dashboard(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDashboardResponse:
    """Return IT helpdesk analytics, category/priority breakdowns, and recent tickets."""
    return build_admin_dashboard(db)


@router.get("/users", response_model=list[UserWithStatsResponse])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[UserWithStatsResponse]:
    """List all registered users with their ticket volume statistics."""
    users = (
        db.query(User)
        .options(joinedload(User.tickets))
        .order_by(User.created_at.desc())
        .all()
    )
    return [
        UserWithStatsResponse(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            department=u.department,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at,
            ticket_count=len(u.tickets),
            open_ticket_count=sum(1 for t in u.tickets if t.status in ("Open", "In Progress")),
        )
        for u in users
    ]
