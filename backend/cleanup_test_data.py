from sqlalchemy import delete

from app.database import SessionLocal
from app.models import (
    ApplicationStatusHistory,
    Application,
    AuditLog,
    CompanyVerification,
    Company,
    ConversationParticipant,
    Conversation,
    Document,
    EventParticipant,
    Event,
    Invitation,
    Message,
    ModerationAction,
    Notification,
    Opportunity,
    PasswordResetToken,
    Proposal,
    RefreshToken,
    Report,
    StudentCertification,
    StudentCompetency,
    StudentEducation,
    StudentExperience,
    StudentLanguage,
    StudentProject,
    Student,
    SystemSetting,
    User,
)


session = SessionLocal()
try:
    operational_models = (
        ApplicationStatusHistory,
        Application,
        AuditLog,
        CompanyVerification,
        Company,
        ConversationParticipant,
        Conversation,
        Document,
        EventParticipant,
        Event,
        Invitation,
        Message,
        ModerationAction,
        Notification,
        Opportunity,
        PasswordResetToken,
        Proposal,
        RefreshToken,
        Report,
        StudentCertification,
        StudentCompetency,
        StudentEducation,
        StudentExperience,
        StudentLanguage,
        StudentProject,
        Student,
        SystemSetting,
    )

    for model in operational_models:
        session.execute(delete(model))

    session.execute(delete(User).where(User.role != "ADMIN"))

    admin = session.query(User).filter(User.role == "ADMIN").first()
    if admin:
        admin.is_active = True
        admin.email_verified = True

    session.commit()
finally:
    session.close()
