"""Pydantic v2 request and response schemas for input validation and serialization.

Notice how `UserResponse` deliberately omits `password_hash` so sensitive data
is never accidentally sent back in an API response.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Allowed domain constants shared across validation and API docs.
TicketCategory = Literal[
    "Internet & Wi-Fi",
    "Laptop Performance",
    "Software Installation",
    "Printer Configuration",
    "Account Access",
    "Email Problems",
    "VPN Connectivity",
    "Other",
]

TicketPriority = Literal["Low", "Medium", "High", "Critical"]
TicketStatus = Literal["Open", "In Progress", "Resolved", "Closed"]
UserRole = Literal["employee", "admin"]


# ---------------------------
# Authentication & User Schemas
# ---------------------------


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    department: str = Field(default="Engineering", min_length=2, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=100)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    department: str
    role: UserRole
    is_active: bool
    created_at: datetime


class UserWithStatsResponse(UserResponse):
    ticket_count: int = 0
    open_ticket_count: int = 0


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ---------------------------
# Ticket & Comment Schemas
# ---------------------------


class TicketCreateRequest(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=4000)
    category: TicketCategory = "Other"
    priority: TicketPriority = "Medium"
    chat_session_id: int | None = None


class TicketUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    category: TicketCategory | None = None
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    resolution_note: str | None = Field(default=None, max_length=2000)
    assigned_to_id: int | None = None


class TicketCommentCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    is_internal: bool = False


class TicketCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    user_id: int
    author_name: str
    author_role: str
    content: str
    is_internal: bool
    created_at: datetime


class TicketSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_number: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    resolution_note: str | None = None
    user_id: int
    creator_name: str
    creator_email: str
    creator_department: str
    assigned_to_id: int | None = None
    assignee_name: str | None = None
    chat_session_id: int | None = None
    comment_count: int = 0
    created_at: datetime
    updated_at: datetime


class TicketDetailResponse(TicketSummaryResponse):
    comments: list[TicketCommentResponse] = []


# ---------------------------
# AI Chatbot Schemas
# ---------------------------


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: int | None = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    ai_mode: str | None = None
    should_escalate: bool = False
    suggested_category: str | None = None
    suggested_priority: str | None = None
    suggested_title: str | None = None
    created_at: datetime


class ChatSessionSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime


class ChatSessionDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[ChatMessageResponse] = []


class ChatReplyResponse(BaseModel):
    session_id: int
    session_title: str
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


# ---------------------------
# Dashboard & Analytics Schemas
# ---------------------------


class BreakdownItem(BaseModel):
    label: str
    count: int


class AdminDashboardResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    critical_tickets: int
    total_users: int
    total_chat_sessions: int
    resolution_rate: float
    tickets_by_category: list[BreakdownItem]
    tickets_by_priority: list[BreakdownItem]
    recent_tickets: list[TicketSummaryResponse]


class EmployeeDashboardResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    chat_sessions: int
    recent_tickets: list[TicketSummaryResponse]
