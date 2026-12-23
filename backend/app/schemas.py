from datetime import datetime
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=10)
    full_name: str
    role: str = Field(pattern="^(STUDENT|COMPANY)$")


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool


class OpportunityCreate(BaseModel):
    title: str
    description: str
    opportunity_type: str
    modality: str
    location: str | None = None
    vacancies: int = Field(default=1, ge=1)
    minimum_gpa: float | None = Field(default=None, ge=0, le=20)
    required_skills: str | None = None
    deadline: datetime | None = None


class OpportunityResponse(OpportunityCreate):
    id: int
    company_id: int
    status: str


class ApplicationCreate(BaseModel):
    motivation: str | None = None


class ApplicationResponse(BaseModel):
    id: int
    student_id: int
    opportunity_id: int
    status: str
    compatibility_score: int


class RefreshRequest(BaseModel):
    refresh_token: str


class InvitationCreate(BaseModel):
    student_id: int
    opportunity_id: int | None = None
    message: str = Field(min_length=1)


class InvitationResponse(BaseModel):
    id: int
    company_id: int
    student_id: int
    opportunity_id: int | None
    message: str
    status: str


class ProposalCreate(BaseModel):
    student_id: int
    opportunity_id: int | None = None
    title: str = Field(min_length=3)
    message: str = Field(min_length=1)


class ProposalResponse(BaseModel):
    id: int
    company_id: int
    student_id: int
    opportunity_id: int | None
    title: str
    message: str
    status: str


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(SENT|VIEWED|IN_REVIEW|PRESELECTED|INTERVIEW|SELECTED|NOT_SELECTED|WITHDRAWN)$")


class VerificationUpdate(BaseModel):
    status: str = Field(pattern="^(PENDING|IN_REVIEW|VERIFIED|OBSERVED|REJECTED|SUSPENDED)$")
    observations: str | None = None


class ReportCreate(BaseModel):
    target_type: str = Field(pattern="^(COMPANY|OPPORTUNITY|USER|MESSAGE)$")
    target_id: int
    category: str = Field(min_length=3)
    description: str = Field(min_length=10)


class ReportResolution(BaseModel):
    status: str = Field(pattern="^(INVESTIGATING|RESOLVED|DISMISSED)$")
    resolution: str = Field(min_length=5)


class ConversationMessageCreate(BaseModel):
    other_user_id: int
    opportunity_id: int | None = None
    body: str = Field(min_length=1)


class PasswordResetRequest(BaseModel):
    email: str


class PasswordResetComplete(BaseModel):
    token: str = Field(min_length=32)
    new_password: str = Field(min_length=10)


class AdminUserUpdate(BaseModel):
    email: str | None = Field(default=None, min_length=3, max_length=255)
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: str | None = Field(default=None, pattern="^(STUDENT|COMPANY|ADMIN)$")
    is_active: bool | None = None
    reason: str | None = Field(default=None, max_length=500)
