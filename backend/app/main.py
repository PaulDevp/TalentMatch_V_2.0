from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File, Query, Request
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from datetime import datetime, timedelta, timezone
import csv, hashlib, io, os, secrets, uuid
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from jose import jwt, JWTError
from .database import engine, get_db, Base, SessionLocal
from .config import settings
from .models import (
    User, Company, Student, Opportunity, Application, Invitation, AuditLog,
    RefreshToken, CompanyVerification, Proposal, Conversation,
    ConversationParticipant, Message, Event, EventParticipant, Report, Notification, Document,
    PasswordResetToken, StudentCompetency, StudentEducation, StudentExperience,
    StudentProject, StudentCertification, StudentLanguage, ApplicationStatusHistory,
    ModerationAction, SystemSetting,
)
from .schemas import (
    RegisterRequest, LoginRequest, TokenResponse, OpportunityCreate, OpportunityResponse,
    ApplicationCreate, ApplicationResponse, RefreshRequest, InvitationCreate,
    ProposalCreate, ApplicationStatusUpdate, VerificationUpdate, ReportCreate,
    ReportResolution, ConversationMessageCreate, PasswordResetRequest, PasswordResetComplete,
    AdminUserUpdate,
)
from .security import hash_password, verify_password, create_access_token, create_refresh_token, get_current_user, require_role
from .compatibility import calculate_compatibility
from .optimization import optimize_assignments

Base.metadata.create_all(bind=engine)
app = FastAPI(title="TalentMatch API", version="0.1.0")
cors_origins = {x.strip() for x in settings.cors_origins.split(",") if x.strip()}
cors_origins.add("https://talent-match-v-2-0.vercel.app")
app.add_middleware(CORSMiddleware, allow_origins=sorted(cors_origins),
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


class RequestRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.requests: dict[str, list[float]] = {}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/auth/"):
            key = f"{request.client.host if request.client else 'unknown'}:{path}"
            now = datetime.now(timezone.utc).timestamp()
            window = [timestamp for timestamp in self.requests.get(key, []) if now - timestamp < 60]
            if len(window) >= 20:
                raise HTTPException(429, "Demasiadas solicitudes. Inténtalo nuevamente en un minuto.")
            window.append(now)
            self.requests[key] = window
        return await call_next(request)


app.add_middleware(RequestRateLimitMiddleware)


class ConnectionManager:
    def __init__(self):
        self.connections: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.connections.setdefault(user_id, set()).add(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket):
        sockets = self.connections.get(user_id)
        if sockets:
            sockets.discard(websocket)
            if not sockets:
                self.connections.pop(user_id, None)

    async def send(self, user_id: int, payload: dict):
        for websocket in list(self.connections.get(user_id, set())):
            try:
                await websocket.send_json(payload)
            except RuntimeError:
                self.disconnect(user_id, websocket)


ws_manager = ConnectionManager()


def audit(db: Session, actor_id: int | None, action: str, resource: str, resource_id: str, details: str | None = None):
    db.add(AuditLog(actor_id=actor_id, action=action, resource=resource, resource_id=resource_id, details=details))


def notify(db: Session, user_id: int, title: str, body: str, notification_type: str):
    db.add(Notification(user_id=user_id, title=title, body=body, type=notification_type))


def store_refresh_token(db: Session, user: User, token: str):
    digest = hashlib.sha256(token.encode()).hexdigest()
    db.add(RefreshToken(
        user_id=user.id,
        token_hash=digest,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days),
    ))


@app.on_event("startup")
def seed_admin():
    db = SessionLocal()
    try:
        admin = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
        if not admin and settings.admin_password:
            db.add(User(
                email=settings.admin_email.lower(),
                password_hash=hash_password(settings.admin_password),
                full_name="Administrador TALENTMATCH",
                role="ADMIN",
                email_verified=True,
            ))
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "talentmatch-api"}


@app.post("/api/auth/register", response_model=TokenResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(409, "El correo ya está registrado")
    user = User(email=payload.email.lower(), password_hash=hash_password(payload.password),
                full_name=payload.full_name, role=payload.role)
    db.add(user)
    db.flush()
    if payload.role == "STUDENT":
        db.add(Student(user_id=user.id))
    else:
        db.flush()
        db.add(Company(
            user_id=user.id,
            legal_name=user.full_name,
            commercial_name=user.full_name,
            ruc=f"PENDING-{user.id}",
            sector="Por definir",
        ))
    access = create_access_token(user)
    refresh = create_refresh_token(user)
    store_refresh_token(db, user, refresh)
    audit(db, user.id, "REGISTER", "USER", str(user.id))
    db.commit()
    return {"access_token": access, "refresh_token": refresh,
            "role": user.role}


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Correo o contraseña incorrectos")
    if not user.is_active:
        raise HTTPException(401, "Usuario inactivo")
    access = create_access_token(user)
    refresh = create_refresh_token(user)
    store_refresh_token(db, user, refresh)
    audit(db, user.id, "LOGIN", "USER", str(user.id))
    db.commit()
    return {"access_token": access, "refresh_token": refresh,
            "role": user.role}


@app.post("/api/auth/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(payload.refresh_token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if claims.get("type") != "refresh":
            raise JWTError()
        user = db.get(User, int(claims["sub"]))
    except (JWTError, KeyError, ValueError):
        raise HTTPException(401, "Refresh token inválido")
    if not user or not user.is_active:
        raise HTTPException(401, "Usuario inactivo")
    digest = hashlib.sha256(payload.refresh_token.encode()).hexdigest()
    row = db.scalar(select(RefreshToken).where(
        RefreshToken.token_hash == digest,
        RefreshToken.user_id == user.id,
        RefreshToken.revoked.is_(False),
    ))
    if not row:
        raise HTTPException(401, "Refresh token revocado")
    if row.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        row.revoked = True
        db.commit()
        raise HTTPException(401, "Refresh token expirado")
    row.revoked = True
    access = create_access_token(user)
    refresh_token = create_refresh_token(user)
    store_refresh_token(db, user, refresh_token)
    db.commit()
    return {"access_token": access, "refresh_token": refresh_token, "role": user.role}


@app.post("/api/auth/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user:
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        db.add(PasswordResetToken(
            user_id=user.id,
            token_hash=digest,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        ))
        audit(db, user.id, "REQUEST_PASSWORD_RESET", "USER", str(user.id))
        db.commit()
    return {"message": "Si el correo existe, se enviará una solicitud de recuperación"}


@app.post("/api/auth/password-reset/complete")
def complete_password_reset(payload: PasswordResetComplete, db: Session = Depends(get_db)):
    digest = hashlib.sha256(payload.token.encode()).hexdigest()
    row = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == digest,
        PasswordResetToken.used.is_(False),
    ))
    if not row:
        raise HTTPException(400, "Token de recuperación inválido")
    if row.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(400, "Token de recuperación expirado")
    user = db.get(User, row.user_id)
    if not user:
        raise HTTPException(400, "Usuario no encontrado")
    user.password_hash = hash_password(payload.new_password)
    row.used = True
    audit(db, user.id, "RESET_PASSWORD", "USER", str(user.id))
    db.commit()
    return {"message": "Contraseña actualizada"}


@app.get("/api/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}


@app.post("/api/auth/logout")
def logout(payload: RefreshRequest, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    digest = hashlib.sha256(payload.refresh_token.encode()).hexdigest()
    rows = db.scalars(select(RefreshToken).where(
        RefreshToken.user_id == user.id,
        RefreshToken.token_hash == digest,
        RefreshToken.revoked.is_(False),
    ))
    revoked = 0
    for row in rows:
        row.revoked = True
        revoked += 1
    audit(db, user.id, "LOGOUT", "USER", str(user.id))
    db.commit()
    return {"revoked": revoked}


@app.post("/api/opportunities", response_model=OpportunityResponse)
def create_opportunity(payload: OpportunityCreate, user: User = Depends(require_role("COMPANY")),
                       db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        company = Company(user_id=user.id, legal_name=user.full_name, commercial_name=user.full_name,
                          ruc=f"PENDING-{user.id}", sector="Por definir")
        db.add(company)
        db.flush()
    if company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada para publicar convocatorias")
    opportunity = Opportunity(company_id=company.id, **payload.model_dump(), status="PUBLISHED")
    db.add(opportunity)
    db.flush()
    audit(db, user.id, "CREATE", "OPPORTUNITY", str(opportunity.id))
    db.commit()
    db.refresh(opportunity)
    return opportunity


@app.get("/api/me/company")
def get_company_profile(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        return {"verification_status": "PENDING"}
    return {"id": company.id, "legal_name": company.legal_name,
            "commercial_name": company.commercial_name, "ruc": company.ruc,
            "sector": company.sector, "description": company.description,
            "website": company.website, "verification_status": company.verification_status}


@app.patch("/api/me/company")
def update_company_profile(payload: dict, user: User = Depends(require_role("COMPANY")),
                           db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        company = Company(user_id=user.id, legal_name=user.full_name,
                          commercial_name=user.full_name, ruc=f"PENDING-{user.id}",
                          sector="Por definir")
        db.add(company)
        db.flush()
    for field in ("legal_name", "commercial_name", "ruc", "sector", "description", "website"):
        if field in payload:
            setattr(company, field, payload[field])
    audit(db, user.id, "UPDATE_COMPANY_PROFILE", "COMPANY", str(company.id))
    db.commit()
    return {"id": company.id, "verification_status": company.verification_status,
            "commercial_name": company.commercial_name, "sector": company.sector}


@app.get("/api/opportunities")
def list_opportunities(db: Session = Depends(get_db), search: str | None = None,
                       modality: str | None = None, status: str = "PUBLISHED"):
    query = select(Opportunity).where(Opportunity.status == status)
    if search:
        query = query.where(Opportunity.title.contains(search))
    if modality:
        query = query.where(Opportunity.modality == modality)
    rows = db.scalars(query.order_by(Opportunity.created_at.desc())).all()
    return [{"id": x.id, "title": x.title, "description": x.description,
             "opportunity_type": x.opportunity_type, "modality": x.modality,
             "location": x.location, "vacancies": x.vacancies, "company_id": x.company_id,
             "required_skills": x.required_skills, "deadline": x.deadline} for x in rows]


@app.get("/api/me/opportunities")
def my_opportunities(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        return []
    rows = db.scalars(select(Opportunity).where(Opportunity.company_id == company.id).order_by(Opportunity.created_at.desc())).all()
    return [{"id": x.id, "title": x.title, "description": x.description,
             "opportunity_type": x.opportunity_type, "modality": x.modality,
             "location": x.location, "vacancies": x.vacancies, "status": x.status,
             "required_skills": x.required_skills, "deadline": x.deadline} for x in rows]


@app.get("/api/me/company/applications")
def company_applications(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        return []
    opportunities = db.scalars(select(Opportunity).where(Opportunity.company_id == company.id)).all()
    opportunity_ids = [item.id for item in opportunities]
    if not opportunity_ids:
        return []
    applications = db.scalars(
        select(Application).where(Application.opportunity_id.in_(opportunity_ids)).order_by(Application.created_at.desc())
    ).all()
    result = []
    for item in applications:
        student = db.get(Student, item.student_id)
        user = db.get(User, student.user_id) if student else None
        competencies = db.scalars(
            select(StudentCompetency).where(StudentCompetency.student_id == item.student_id)
        ).all() if student else []
        experience = db.scalars(
            select(StudentExperience).where(StudentExperience.student_id == item.student_id)
        ).all() if student else []
        projects = db.scalars(
            select(StudentProject).where(StudentProject.student_id == item.student_id)
        ).all() if student else []
        documents = db.scalars(
            select(Document).where(
                Document.owner_user_id == (student.user_id if student else -1),
                Document.is_deleted.is_(False),
            )
        ).all() if student else []
        result.append({
            "id": item.id,
            "student_id": item.student_id,
            "student_name": user.full_name if user else "Estudiante",
            "student_email": user.email if user else None,
            "university": student.university if student else None,
            "career": student.career if student else None,
            "semester": student.semester if student else None,
            "gpa": student.gpa if student else None,
            "location": student.location if student else None,
            "presentation": student.presentation if student else None,
            "profile_completion": student.profile_completion if student else 0,
            "opportunity_id": item.opportunity_id,
            "status": item.status,
            "compatibility_score": item.compatibility_score,
            "motivation": item.motivation,
            "created_at": item.created_at,
            "competencies": [{"name": x.name, "category": x.category, "level": x.level,
                              "validation_status": x.validation_status} for x in competencies],
            "experience": [{"organization": x.organization, "role": x.role,
                            "description": x.description, "start_date": x.start_date,
                            "end_date": x.end_date} for x in experience],
            "projects": [{"name": x.name, "role": x.role, "description": x.description,
                          "url": x.url} for x in projects],
            "documents": [{"id": x.id, "category": x.category, "original_name": x.original_name,
                           "content_type": x.content_type, "size_bytes": x.size_bytes} for x in documents],
        })
    return result


@app.get("/api/me/company/reports")
def company_reports(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        return {"total_opportunities": 0, "active_opportunities": 0,
                "applications": 0, "selected": 0, "in_review": 0,
                "compatibility_average": 0}
    opportunities = db.scalars(select(Opportunity).where(Opportunity.company_id == company.id)).all()
    opportunity_ids = [item.id for item in opportunities]
    applications = db.scalars(
        select(Application).where(Application.opportunity_id.in_(opportunity_ids))
    ).all() if opportunity_ids else []
    scores = [item.compatibility_score for item in applications]
    return {
        "total_opportunities": len(opportunities),
        "active_opportunities": sum(1 for item in opportunities if item.status == "PUBLISHED"),
        "applications": len(applications),
        "selected": sum(1 for item in applications if item.status == "SELECTED"),
        "in_review": sum(1 for item in applications if item.status in {"IN_REVIEW", "PRESELECTED", "INTERVIEW"}),
        "compatibility_average": round(sum(scores) / len(scores), 1) if scores else 0,
    }


@app.get("/api/me/company/reports/export/csv")
def company_reports_csv(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    report = company_reports(user=user, db=db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Métrica", "Valor"])
    for key, value in report.items():
        writer.writerow([key, value])
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=reporte-empresarial.csv"},
    )


@app.patch("/api/opportunities/{opportunity_id}/status")
def change_opportunity_status(opportunity_id: int, payload: dict,
                             user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    status_value = str(payload.get("status", "")).upper()
    if status_value not in {"DRAFT", "PUBLISHED", "PAUSED", "CLOSED"}:
        raise HTTPException(422, "Estado de convocatoria inválido")
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    opportunity = db.get(Opportunity, opportunity_id)
    if not company or not opportunity or opportunity.company_id != company.id:
        raise HTTPException(404, "Convocatoria no encontrada")
    opportunity.status = status_value
    audit(db, user.id, "UPDATE_OPPORTUNITY_STATUS", "OPPORTUNITY", str(opportunity.id), status_value)
    db.commit()
    return {"id": opportunity.id, "status": opportunity.status}


@app.post("/api/opportunities/{opportunity_id}/applications", response_model=ApplicationResponse)
def apply(opportunity_id: int, payload: ApplicationCreate,
          user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    opportunity = db.get(Opportunity, opportunity_id)
    if not opportunity or opportunity.status != "PUBLISHED":
        raise HTTPException(404, "Convocatoria no disponible")
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        raise HTTPException(404, "Perfil estudiantil no encontrado")
    existing = db.scalar(select(Application).where(Application.student_id == student.id,
                                                   Application.opportunity_id == opportunity_id))
    if existing:
        raise HTTPException(409, "Ya enviaste una postulación")
    required = set((opportunity.required_skills or "").lower().replace(";", ",").split(","))
    required.discard("")
    result = calculate_compatibility(student.gpa, opportunity.minimum_gpa, set(), required)
    application = Application(student_id=student.id, opportunity_id=opportunity_id,
                              motivation=payload.motivation, compatibility_score=result["total"])
    db.add(application)
    db.flush()
    company = db.get(Company, opportunity.company_id)
    if company:
        notify(db, company.user_id, "Nueva postulación",
               f"{user.full_name} postuló a {opportunity.title}.", "NEW_APPLICATION")
    audit(db, user.id, "APPLY", "APPLICATION", str(application.id))
    db.commit()
    db.refresh(application)
    return application


@app.get("/api/me/applications")
def my_applications(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(Application).where(Application.student_id == student.id).order_by(Application.created_at.desc())).all()
    return [{"id": x.id, "opportunity_id": x.opportunity_id, "status": x.status,
             "compatibility_score": x.compatibility_score, "created_at": x.created_at} for x in rows]


@app.post("/api/invitations")
def create_invitation(payload: InvitationCreate, user: User = Depends(require_role("COMPANY")),
                      db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company:
        raise HTTPException(404, "Perfil empresarial no encontrado")
    if company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada")
    student = db.get(Student, payload.student_id)
    if not student:
        raise HTTPException(404, "Estudiante no encontrado")
    invitation = Invitation(company_id=company.id, student_id=student.id,
                            opportunity_id=payload.opportunity_id, message=payload.message)
    db.add(invitation)
    db.flush()
    notify(db, student.user_id, "Nueva invitación empresarial",
           f"{company.commercial_name} te ha enviado una invitación.", "INVITATION")
    audit(db, user.id, "INVITE", "INVITATION", str(invitation.id))
    db.commit()
    db.refresh(invitation)
    return {"id": invitation.id, "company_id": invitation.company_id, "student_id": invitation.student_id,
            "opportunity_id": invitation.opportunity_id, "message": invitation.message,
            "status": invitation.status}


@app.get("/api/me/invitations")
def my_invitations(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(Invitation).where(Invitation.student_id == student.id).order_by(Invitation.created_at.desc())).all()
    return [{"id": x.id, "company_id": x.company_id, "opportunity_id": x.opportunity_id,
             "message": x.message, "status": x.status, "created_at": x.created_at} for x in rows]


@app.patch("/api/invitations/{invitation_id}")
def respond_invitation(invitation_id: int, status: str,
                       user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    if status not in {"VIEWED", "ACCEPTED", "REJECTED", "EXPIRED"}:
        raise HTTPException(422, "Estado de invitación inválido")
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    invitation = db.get(Invitation, invitation_id)
    if not student or not invitation or invitation.student_id != student.id:
        raise HTTPException(404, "Invitación no encontrada")
    invitation.status = status
    audit(db, user.id, "RESPOND_INVITATION", "INVITATION", str(invitation.id), status)
    db.commit()
    return {"id": invitation.id, "status": invitation.status}


@app.post("/api/proposals")
def create_proposal(payload: ProposalCreate, user: User = Depends(require_role("COMPANY")),
                    db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company or company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada")
    student = db.get(Student, payload.student_id)
    if not student:
        raise HTTPException(404, "Estudiante no encontrado")
    proposal = Proposal(company_id=company.id, student_id=student.id,
                        opportunity_id=payload.opportunity_id, title=payload.title, message=payload.message)
    db.add(proposal)
    db.flush()
    notify(db, student.user_id, "Nueva propuesta", payload.title, "PROPOSAL")
    audit(db, user.id, "CREATE_PROPOSAL", "PROPOSAL", str(proposal.id))
    db.commit()
    db.refresh(proposal)
    return {"id": proposal.id, "company_id": proposal.company_id, "student_id": proposal.student_id,
            "opportunity_id": proposal.opportunity_id, "title": proposal.title,
            "message": proposal.message, "status": proposal.status}


@app.get("/api/me/proposals")
def my_proposals(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(Proposal).where(Proposal.student_id == student.id).order_by(Proposal.created_at.desc())).all()
    return [{"id": x.id, "company_id": x.company_id, "opportunity_id": x.opportunity_id,
             "title": x.title, "message": x.message, "status": x.status} for x in rows]


@app.patch("/api/proposals/{proposal_id}")
def respond_proposal(proposal_id: int, status: str,
                     user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    if status not in {"ACCEPTED", "REJECTED", "REQUEST_INFO"}:
        raise HTTPException(422, "Estado de propuesta inválido")
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    proposal = db.get(Proposal, proposal_id)
    if not student or not proposal or proposal.student_id != student.id:
        raise HTTPException(404, "Propuesta no encontrada")
    proposal.status = status
    audit(db, user.id, "RESPOND_PROPOSAL", "PROPOSAL", str(proposal.id), status)
    db.commit()
    return {"id": proposal.id, "status": proposal.status}


@app.get("/api/opportunities/{opportunity_id}/applications")
def opportunity_applications(opportunity_id: int, user: User = Depends(require_role("COMPANY")),
                             db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    opportunity = db.get(Opportunity, opportunity_id)
    if not company or not opportunity or opportunity.company_id != company.id:
        raise HTTPException(404, "Convocatoria no encontrada")
    rows = db.scalars(select(Application).where(Application.opportunity_id == opportunity_id).order_by(Application.created_at.desc())).all()
    return [{"id": x.id, "student_id": x.student_id, "status": x.status,
             "motivation": x.motivation, "compatibility_score": x.compatibility_score,
             "created_at": x.created_at} for x in rows]


@app.patch("/api/applications/{application_id}/status")
def update_application_status(application_id: int, payload: ApplicationStatusUpdate,
                              user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if not application:
        raise HTTPException(404, "Postulación no encontrada")
    opportunity = db.get(Opportunity, application.opportunity_id)
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company or not opportunity or opportunity.company_id != company.id:
        raise HTTPException(403, "No puedes modificar esta postulación")
    application.status = payload.status
    student = db.get(Student, application.student_id)
    if student:
        notify(db, student.user_id, "Cambio en tu postulación",
               f"La postulación pasó a estado {payload.status}.", "APPLICATION_STATUS")
    db.add(ApplicationStatusHistory(application_id=application.id, status=payload.status,
                                    changed_by=user.id))
    audit(db, user.id, "UPDATE_APPLICATION_STATUS", "APPLICATION", str(application.id), payload.status)
    db.commit()
    return {"id": application.id, "status": application.status}


@app.patch("/api/applications/{application_id}/withdraw")
def withdraw_application(application_id: int, user: User = Depends(require_role("STUDENT")),
                         db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    application = db.get(Application, application_id)
    if not student or not application or application.student_id != student.id:
        raise HTTPException(404, "Postulación no encontrada")
    if application.status in {"SELECTED", "NOT_SELECTED", "WITHDRAWN"}:
        raise HTTPException(409, "La postulación ya no permite retirarse")
    application.status = "WITHDRAWN"
    audit(db, user.id, "WITHDRAW_APPLICATION", "APPLICATION", str(application.id))
    db.commit()
    return {"id": application.id, "status": application.status}


@app.get("/api/talent-discovery")
def talent_discovery(career: str | None = None, university: str | None = None,
                     minimum_gpa: float | None = None, location: str | None = None,
                     user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company or company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada")
    query = select(Student)
    if career:
        query = query.where(Student.career.contains(career))
    if university:
        query = query.where(Student.university.contains(university))
    if minimum_gpa is not None:
        query = query.where(Student.gpa >= minimum_gpa)
    if location:
        query = query.where(Student.location.contains(location))
    rows = db.scalars(query.order_by(Student.profile_completion.desc())).all()
    return [{"id": x.id, "user_id": x.user_id, "career": x.career, "university": x.university,
             "semester": x.semester, "gpa": x.gpa, "location": x.location,
             "presentation": x.presentation, "profile_completion": x.profile_completion} for x in rows]


@app.post("/api/conversations/messages")
def send_conversation_message(payload: ConversationMessageCreate,
                              user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    other = db.get(User, payload.other_user_id)
    if not other or other.role not in {"STUDENT", "COMPANY"} or other.id == user.id:
        raise HTTPException(400, "Destinatario inválido")
    if user.role not in {"STUDENT", "COMPANY"}:
        raise HTTPException(403, "No tienes permisos de mensajería")
    legitimate = False
    if user.role == "STUDENT":
        student = db.scalar(select(Student).where(Student.user_id == user.id))
        if student:
            legitimate = db.scalar(select(Invitation).where(
                Invitation.student_id == student.id,
                Invitation.status == "ACCEPTED",
            )) is not None or db.scalar(select(Application).where(
                Application.student_id == student.id,
            )) is not None
    else:
        company = db.scalar(select(Company).where(Company.user_id == user.id))
        if company:
            legitimate = company.verification_status == "VERIFIED"
    if not legitimate:
        raise HTTPException(403, "No existe una relación legítima para iniciar el chat")
    conversation = db.scalar(select(Conversation).join(ConversationParticipant).where(
        ConversationParticipant.user_id == user.id,
        Conversation.opportunity_id == payload.opportunity_id,
    ))
    if not conversation:
        conversation = Conversation(opportunity_id=payload.opportunity_id)
        db.add(conversation)
        db.flush()
        db.add(ConversationParticipant(conversation_id=conversation.id, user_id=user.id))
        db.add(ConversationParticipant(conversation_id=conversation.id, user_id=other.id))
    message = Message(conversation_id=conversation.id, sender_id=user.id, body=payload.body)
    db.add(message)
    notify(db, other.id, "Nuevo mensaje", "Recibiste un mensaje nuevo.", "MESSAGE")
    db.commit()
    db.refresh(message)
    return {"conversation_id": conversation.id, "message_id": message.id, "body": message.body,
            "created_at": message.created_at}


@app.get("/api/me/notifications")
def my_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)).all()
    return [{"id": x.id, "title": x.title, "body": x.body, "type": x.type,
             "is_read": x.is_read, "created_at": x.created_at} for x in rows]


@app.get("/api/me/conversations")
def my_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conversation_ids = db.scalars(
        select(ConversationParticipant.conversation_id).where(
            ConversationParticipant.user_id == user.id
        )
    ).all()
    if not conversation_ids:
        return []
    conversations = db.scalars(
        select(Conversation).where(Conversation.id.in_(conversation_ids)).order_by(Conversation.created_at.desc())
    ).all()
    result = []
    for conversation in conversations:
        messages = db.scalars(
            select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at)
        ).all()
        participants = db.scalars(
            select(ConversationParticipant).where(
                ConversationParticipant.conversation_id == conversation.id,
                ConversationParticipant.user_id != user.id,
            )
        ).all()
        unread = sum(1 for message in messages if message.sender_id != user.id and not message.is_read)
        result.append({
            "id": conversation.id,
            "opportunity_id": conversation.opportunity_id,
            "participant_ids": [participant.user_id for participant in participants],
            "unread": unread,
            "messages": [{"id": message.id, "sender_id": message.sender_id,
                          "body": message.body, "is_read": message.is_read,
                          "created_at": message.created_at} for message in messages],
        })
    return result


@app.patch("/api/conversations/{conversation_id}/read")
def mark_conversation_read(conversation_id: int, user: User = Depends(get_current_user),
                           db: Session = Depends(get_db)):
    participant = db.scalar(select(ConversationParticipant).where(
        ConversationParticipant.conversation_id == conversation_id,
        ConversationParticipant.user_id == user.id,
    ))
    if not participant:
        raise HTTPException(404, "Conversación no encontrada")
    rows = db.scalars(select(Message).where(
        Message.conversation_id == conversation_id,
        Message.sender_id != user.id,
        Message.is_read.is_(False),
    ))
    count = 0
    for message in rows:
        message.is_read = True
        count += 1
    db.commit()
    return {"conversation_id": conversation_id, "marked_read": count}


@app.patch("/api/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    notification = db.get(Notification, notification_id)
    if not notification or notification.user_id != user.id:
        raise HTTPException(404, "Notificación no encontrada")
    notification.is_read = True
    db.commit()
    return {"id": notification.id, "is_read": True}


@app.post("/api/reports")
def create_report(payload: ReportCreate, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    report = Report(reporter_id=user.id, target_type=payload.target_type,
                    target_id=payload.target_id, category=payload.category,
                    description=payload.description)
    db.add(report)
    db.flush()
    notify(db, user.id, "Reporte recibido",
           "Tu reporte fue registrado y será revisado por el equipo de supervisión.", "REPORT")
    audit(db, user.id, "CREATE_REPORT", "REPORT", str(report.id))
    db.commit()
    return {"id": report.id, "status": report.status}


@app.get("/api/admin/summary")
def admin_summary(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "students": db.scalar(select(func.count()).select_from(User).where(User.role == "STUDENT")) or 0,
        "companies": db.scalar(select(func.count()).select_from(User).where(User.role == "COMPANY")) or 0,
        "pending_verifications": db.scalar(select(func.count()).select_from(Company).where(Company.verification_status.in_(["PENDING", "IN_REVIEW"]))) or 0,
        "opportunities": db.scalar(select(func.count()).select_from(Opportunity)) or 0,
        "pending_reports": db.scalar(select(func.count()).select_from(Report).where(Report.status == "PENDING")) or 0,
    }


@app.post("/api/me/email-verification/request")
def request_email_verification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = secrets.token_urlsafe(32)
    db.add(PasswordResetToken(user_id=user.id,
                              token_hash=hashlib.sha256(token.encode()).hexdigest(),
                              expires_at=datetime.now(timezone.utc) + timedelta(hours=24)))
    audit(db, user.id, "REQUEST_EMAIL_VERIFICATION", "USER", str(user.id))
    db.commit()
    return {"message": "Solicitud de verificación registrada"}


@app.post("/api/me/email-verification/confirm")
def confirm_email_verification(payload: dict, user: User = Depends(get_current_user),
                               db: Session = Depends(get_db)):
    token = str(payload.get("token", "")).strip()
    if not token:
        raise HTTPException(422, "Token obligatorio")
    digest = hashlib.sha256(token.encode()).hexdigest()
    row = db.scalar(select(PasswordResetToken).where(
        PasswordResetToken.token_hash == digest,
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used.is_(False),
    ))
    if not row:
        raise HTTPException(400, "Token de verificación inválido")
    if row.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(400, "Token de verificación expirado")
    user.email_verified = True
    row.used = True
    audit(db, user.id, "VERIFY_EMAIL", "USER", str(user.id))
    db.commit()
    return {"email_verified": True}


@app.get("/api/admin/companies")
def admin_companies(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Company).order_by(Company.created_at.desc())).all()
    return [{"id": x.id, "user_id": x.user_id, "legal_name": x.legal_name,
             "commercial_name": x.commercial_name, "ruc": x.ruc, "sector": x.sector,
             "verification_status": x.verification_status, "created_at": x.created_at} for x in rows]


@app.patch("/api/admin/companies/{company_id}/verification")
def update_company_verification(company_id: int, payload: VerificationUpdate,
                                user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(404, "Empresa no encontrada")
    company.verification_status = payload.status
    db.add(CompanyVerification(company_id=company.id, admin_id=user.id,
                               status=payload.status, observations=payload.observations))
    notify(db, company.user_id, "Estado de verificación actualizado",
           f"Tu solicitud ahora está: {payload.status}.", "VERIFICATION")
    audit(db, user.id, "UPDATE_COMPANY_VERIFICATION", "COMPANY", str(company.id),
          f"{payload.status}: {payload.observations or ''}")
    db.commit()
    return {"id": company.id, "verification_status": company.verification_status}


@app.get("/api/admin/reports")
def admin_reports(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Report).order_by(Report.created_at.desc())).all()
    return [{"id": x.id, "reporter_id": x.reporter_id, "target_type": x.target_type,
             "target_id": x.target_id, "category": x.category, "description": x.description,
             "status": x.status, "resolution": x.resolution, "created_at": x.created_at} for x in rows]


@app.get("/api/admin/users")
def admin_users(status: str | None = None, role: str | None = None,
                user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    query = select(User)
    if role:
        query = query.where(User.role == role.upper())
    if status == "ACTIVE":
        query = query.where(User.is_active.is_(True))
    elif status == "SUSPENDED":
        query = query.where(User.is_active.is_(False))
    rows = db.scalars(query.order_by(User.created_at.desc())).all()
    return [{"id": x.id, "email": x.email, "full_name": x.full_name, "role": x.role,
             "is_active": x.is_active, "email_verified": x.email_verified,
             "created_at": x.created_at} for x in rows]


@app.patch("/api/admin/users/{user_id}/account")
def update_account_status(user_id: int, payload: AdminUserUpdate,
                          user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(404, "Usuario no encontrado")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "Debes indicar al menos un cambio")

    new_email = target.email
    if payload.email is not None:
        new_email = payload.email.strip().lower()
        if not new_email:
            raise HTTPException(422, "El correo es obligatorio")
        duplicate = db.scalar(select(User).where(
            func.lower(User.email) == new_email,
            User.id != target.id,
        ))
        if duplicate:
            raise HTTPException(409, "El correo ya está registrado")

    new_name = target.full_name
    if payload.full_name is not None:
        new_name = payload.full_name.strip()
        if not new_name:
            raise HTTPException(422, "El nombre es obligatorio")

    new_role = payload.role or target.role
    new_is_active = target.is_active if payload.is_active is None else payload.is_active
    role_changed = new_role != target.role
    status_changed = new_is_active != target.is_active
    if user.id == target.id and (role_changed or status_changed):
        raise HTTPException(403, "No puedes cambiar tu propio rol o estado")

    if role_changed or status_changed:
        reason = (payload.reason or "").strip()
        if not reason:
            raise HTTPException(422, "El motivo es obligatorio para cambiar rol o estado")
    else:
        reason = (payload.reason or "").strip()

    if target.role == "ADMIN" and (new_role != "ADMIN" or not new_is_active):
        other_active_admins = db.scalar(select(func.count()).select_from(User).where(
            User.role == "ADMIN",
            User.is_active.is_(True),
            User.id != target.id,
        )) or 0
        if other_active_admins == 0:
            raise HTTPException(409, "No puedes desactivar o cambiar el rol del último administrador")

    previous_email = target.email
    previous_name = target.full_name
    previous_role = target.role
    previous_is_active = target.is_active
    target.email = new_email
    target.full_name = new_name
    target.role = new_role
    target.is_active = new_is_active

    if new_role == "STUDENT" and not db.scalar(
        select(Student).where(Student.user_id == target.id)
    ):
        db.add(Student(user_id=target.id))
    elif new_role == "COMPANY" and not db.scalar(
        select(Company).where(Company.user_id == target.id)
    ):
        db.add(Company(
            user_id=target.id,
            legal_name=new_name,
            commercial_name=new_name,
            ruc=f"PENDING-{target.id}",
            sector="Por definir",
        ))

    if status_changed:
        active_refresh_tokens = db.scalars(select(RefreshToken).where(
            RefreshToken.user_id == target.id,
            RefreshToken.revoked.is_(False),
        ))
        for token in active_refresh_tokens:
            token.revoked = True
        db.add(ModerationAction(
            admin_id=user.id,
            target_type="USER",
            target_id=target.id,
            action="REACTIVATE" if new_is_active else "SUSPEND",
            reason=reason,
        ))
        notify(db, target.id, "Estado de cuenta actualizado",
               "Tu cuenta fue " + ("reactivada" if new_is_active else "suspendida") + ".", "ACCOUNT")

    audit(db, user.id, "UPDATE_USER", "USER", str(target.id),
          f"email: {previous_email} -> {new_email}; nombre: {previous_name} -> {new_name}; "
          f"rol: {previous_role} -> {new_role}; activo: {previous_is_active} -> {new_is_active}; "
          f"motivo: {reason or 'edición de perfil'}")
    db.commit()
    return {
        "id": target.id,
        "email": target.email,
        "full_name": target.full_name,
        "role": target.role,
        "is_active": target.is_active,
    }


@app.get("/api/admin/audit")
def admin_audit(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(200)).all()
    return [{"id": x.id, "actor_id": x.actor_id, "action": x.action, "resource": x.resource,
             "resource_id": x.resource_id, "details": x.details, "created_at": x.created_at} for x in rows]


@app.post("/api/admin/moderation")
def create_moderation_action(payload: dict, user: User = Depends(require_role("ADMIN")),
                             db: Session = Depends(get_db)):
    target_type = str(payload.get("target_type", "")).upper()
    target_id = payload.get("target_id")
    action = str(payload.get("action", "")).upper()
    reason = str(payload.get("reason", "")).strip()
    if target_type not in {"OPPORTUNITY", "USER", "REPORT"} or not isinstance(target_id, int) or not action or len(reason) < 5:
        raise HTTPException(422, "Datos de moderación inválidos")
    row = ModerationAction(admin_id=user.id, target_type=target_type,
                           target_id=target_id, action=action, reason=reason)
    db.add(row)
    audit(db, user.id, "MODERATION_ACTION", target_type, str(target_id),
          f"{action}: {reason}")
    db.commit()
    db.refresh(row)
    return {"id": row.id, "target_type": row.target_type, "target_id": row.target_id,
            "action": row.action, "reason": row.reason}


@app.get("/api/admin/settings")
def get_system_settings(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    rows = db.scalars(select(SystemSetting)).all()
    return {row.key: row.value for row in rows}


@app.patch("/api/admin/settings")
def update_system_settings(payload: dict, user: User = Depends(require_role("ADMIN")),
                          db: Session = Depends(get_db)):
    updated = []
    for key, value in payload.items():
        if not str(key).strip():
            continue
        row = db.get(SystemSetting, str(key))
        if row:
            row.value = str(value)
        else:
            row = SystemSetting(key=str(key), value=str(value), updated_by=user.id)
            db.add(row)
        updated.append(str(key))
    audit(db, user.id, "UPDATE_SYSTEM_SETTINGS", "SETTINGS", ",".join(updated))
    db.commit()
    return {"updated": updated}


@app.patch("/api/admin/reports/{report_id}")
def resolve_report(report_id: int, payload: ReportResolution,
                   user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    report.status = payload.status
    report.resolution = payload.resolution
    audit(db, user.id, "RESOLVE_REPORT", "REPORT", str(report.id),
          f"{payload.status}: {payload.resolution}")
    db.commit()
    return {"id": report.id, "status": report.status, "resolution": report.resolution}


@app.patch("/api/me/student-profile")
def update_student_profile(payload: dict, user: User = Depends(require_role("STUDENT")),
                           db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        student = Student(user_id=user.id)
        db.add(student)
        db.flush()
    allowed = {"university", "career", "semester", "gpa", "location", "presentation"}
    completed = 0
    for field, value in payload.items():
        if field in allowed:
            setattr(student, field, value)
    for field in allowed:
        if getattr(student, field) not in (None, ""):
            completed += 1
    student.profile_completion = round(completed / len(allowed) * 100)
    audit(db, user.id, "UPDATE_PROFILE", "STUDENT", str(student.id))
    db.commit()
    return {"id": student.id, "profile_completion": student.profile_completion,
            "career": student.career, "university": student.university,
            "semester": student.semester, "gpa": student.gpa,
            "location": student.location, "presentation": student.presentation}


@app.get("/api/me/student-profile")
def get_student_profile(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return {"profile_completion": 0}
    return {"id": student.id, "profile_completion": student.profile_completion,
            "career": student.career, "university": student.university,
            "semester": student.semester, "gpa": student.gpa,
            "location": student.location, "presentation": student.presentation}


@app.get("/api/me/competencies")
def list_competencies(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentCompetency).where(StudentCompetency.student_id == student.id).order_by(StudentCompetency.created_at.desc())).all()
    return [{"id": x.id, "name": x.name, "category": x.category, "level": x.level,
             "description": x.description, "validation_status": x.validation_status} for x in rows]


@app.post("/api/me/competencies")
def create_competency(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        raise HTTPException(404, "Perfil estudiantil no encontrado")
    name = str(payload.get("name", "")).strip()
    if len(name) < 2:
        raise HTTPException(422, "El nombre de la competencia es obligatorio")
    competency = StudentCompetency(
        student_id=student.id, name=name,
        category=str(payload.get("category", "Profesional")),
        level=max(1, min(5, int(payload.get("level", 1)))),
        description=payload.get("description"),
        evidence_url=payload.get("evidence_url"),
    )
    db.add(competency)
    audit(db, user.id, "CREATE_COMPETENCY", "COMPETENCY", name)
    db.commit()
    db.refresh(competency)
    return {"id": competency.id, "name": competency.name, "category": competency.category,
            "level": competency.level, "validation_status": competency.validation_status}


@app.delete("/api/me/competencies/{competency_id}")
def delete_competency(competency_id: int, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    competency = db.get(StudentCompetency, competency_id)
    if not student or not competency or competency.student_id != student.id:
        raise HTTPException(404, "Competencia no encontrada")
    db.delete(competency)
    db.commit()
    return {"deleted": True}


@app.get("/api/me/education")
def list_education(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentEducation).where(StudentEducation.student_id == student.id)).all()
    return [{"id": x.id, "institution": x.institution, "degree": x.degree,
             "start_date": x.start_date, "end_date": x.end_date, "status": x.status} for x in rows]


@app.post("/api/me/education")
def create_education(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student or not str(payload.get("institution", "")).strip() or not str(payload.get("degree", "")).strip():
        raise HTTPException(422, "Institución y carrera son obligatorias")
    row = StudentEducation(student_id=student.id, institution=payload["institution"], degree=payload["degree"],
                            start_date=payload.get("start_date"), end_date=payload.get("end_date"),
                            status=str(payload.get("status", "IN_PROGRESS")))
    db.add(row)
    audit(db, user.id, "CREATE_EDUCATION", "EDUCATION", payload["institution"])
    db.commit()
    db.refresh(row)
    return {"id": row.id, "institution": row.institution, "degree": row.degree}


@app.get("/api/me/experience")
def list_experience(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentExperience).where(StudentExperience.student_id == student.id)).all()
    return [{"id": x.id, "organization": x.organization, "role": x.role,
             "description": x.description, "start_date": x.start_date, "end_date": x.end_date} for x in rows]


@app.post("/api/me/experience")
def create_experience(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student or not str(payload.get("organization", "")).strip() or not str(payload.get("role", "")).strip():
        raise HTTPException(422, "Organización y cargo son obligatorios")
    row = StudentExperience(student_id=student.id, organization=payload["organization"], role=payload["role"],
                            description=payload.get("description"), start_date=payload.get("start_date"),
                            end_date=payload.get("end_date"))
    db.add(row)
    audit(db, user.id, "CREATE_EXPERIENCE", "EXPERIENCE", payload["organization"])
    db.commit()
    db.refresh(row)
    return {"id": row.id, "organization": row.organization, "role": row.role}


@app.get("/api/me/projects")
def list_projects(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentProject).where(StudentProject.student_id == student.id).order_by(StudentProject.created_at.desc())).all()
    return [{"id": x.id, "name": x.name, "description": x.description, "role": x.role, "url": x.url} for x in rows]


@app.post("/api/me/projects")
def create_project(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    name = str(payload.get("name", "")).strip()
    if not student or not name:
        raise HTTPException(422, "El nombre del proyecto es obligatorio")
    row = StudentProject(student_id=student.id, name=name, description=payload.get("description"),
                         role=payload.get("role"), url=payload.get("url"))
    db.add(row)
    audit(db, user.id, "CREATE_PROJECT", "PROJECT", name)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "name": row.name}


@app.get("/api/me/certifications")
def list_certifications(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentCertification).where(StudentCertification.student_id == student.id).order_by(StudentCertification.created_at.desc())).all()
    return [{"id": x.id, "name": x.name, "issuer": x.issuer,
             "issue_date": x.issue_date, "credential_url": x.credential_url} for x in rows]


@app.post("/api/me/certifications")
def create_certification(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    name = str(payload.get("name", "")).strip()
    issuer = str(payload.get("issuer", "")).strip()
    if not student or not name or not issuer:
        raise HTTPException(422, "Nombre y entidad emisora son obligatorios")
    row = StudentCertification(student_id=student.id, name=name, issuer=issuer,
                                issue_date=payload.get("issue_date"), credential_url=payload.get("credential_url"))
    db.add(row)
    audit(db, user.id, "CREATE_CERTIFICATION", "CERTIFICATION", name)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "name": row.name, "issuer": row.issuer}


@app.get("/api/me/languages")
def list_languages(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    if not student:
        return []
    rows = db.scalars(select(StudentLanguage).where(StudentLanguage.student_id == student.id)).all()
    return [{"id": x.id, "language": x.language, "level": x.level} for x in rows]


@app.post("/api/me/languages")
def create_language(payload: dict, user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    language = str(payload.get("language", "")).strip()
    if not student or not language:
        raise HTTPException(422, "El idioma es obligatorio")
    row = StudentLanguage(student_id=student.id, language=language,
                          level=str(payload.get("level", "Básico")))
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "language": row.language, "level": row.level}


@app.get("/api/me/events")
def my_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    event_ids = db.scalars(select(EventParticipant.event_id).where(EventParticipant.user_id == user.id)).all()
    if not event_ids:
        return []
    rows = db.scalars(select(Event).where(Event.id.in_(event_ids)).order_by(Event.start_at)).all()
    return [{"id": x.id, "title": x.title, "description": x.description,
             "start_at": x.start_at, "end_at": x.end_at, "status": x.status} for x in rows]


@app.post("/api/events")
def create_event(payload: dict, user: User = Depends(require_role("COMPANY")),
                 db: Session = Depends(get_db)):
    title = payload.get("title")
    participant_ids = payload.get("participant_ids") or []
    start_at = payload.get("start_at")
    if not title or not start_at:
        raise HTTPException(422, "Título y fecha de inicio son obligatorios")
    try:
        start = datetime.fromisoformat(str(start_at).replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(422, "Fecha de inicio inválida")
    end_at = payload.get("end_at")
    end = datetime.fromisoformat(str(end_at).replace("Z", "+00:00")) if end_at else None
    event = Event(title=title, description=payload.get("description"),
                  start_at=start, end_at=end, created_by=user.id)
    db.add(event)
    db.flush()
    db.add(EventParticipant(event_id=event.id, user_id=user.id, response="ACCEPTED"))
    for participant_id in participant_ids:
        participant = db.get(User, int(participant_id))
        if participant:
            db.add(EventParticipant(event_id=event.id, user_id=participant.id))
    audit(db, user.id, "CREATE_EVENT", "EVENT", str(event.id))
    db.commit()
    return {"id": event.id, "title": event.title, "start_at": event.start_at}


@app.patch("/api/events/{event_id}/response")
def respond_event(event_id: int, payload: dict, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    response = str(payload.get("response", "")).upper()
    if response not in {"ACCEPTED", "DECLINED", "PENDING"}:
        raise HTTPException(422, "Respuesta de evento inválida")
    participant = db.scalar(select(EventParticipant).where(
        EventParticipant.event_id == event_id,
        EventParticipant.user_id == user.id,
    ))
    if not participant:
        raise HTTPException(404, "Evento no encontrado")
    participant.response = response
    audit(db, user.id, "RESPOND_EVENT", "EVENT", str(event_id), response)
    db.commit()
    return {"event_id": event_id, "response": response}


@app.post("/api/optimization/run")
def run_optimization(payload: dict, user: User = Depends(require_role("COMPANY")),
                     db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company or company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada")
    students = payload.get("students")
    opportunities = payload.get("opportunities")
    if not isinstance(students, list) or not isinstance(opportunities, list):
        raise HTTPException(422, "Se requieren listas de estudiantes y oportunidades")
    return optimize_assignments(students, opportunities)


@app.get("/api/me/company/optimization")
def company_optimization(user: User = Depends(require_role("COMPANY")), db: Session = Depends(get_db)):
    company = db.scalar(select(Company).where(Company.user_id == user.id))
    if not company or company.verification_status != "VERIFIED":
        raise HTTPException(403, "La empresa debe estar verificada")
    students = db.scalars(select(Student).where(Student.profile_completion >= 30)).all()
    opportunities = db.scalars(select(Opportunity).where(
        Opportunity.company_id == company.id,
        Opportunity.status == "PUBLISHED",
    )).all()
    student_payload = [{"id": item.id} for item in students]
    opportunity_payload = []
    for opportunity in opportunities:
        required = set((opportunity.required_skills or "").lower().replace(";", ",").split(","))
        required.discard("")
        scores = {}
        eligible = []
        for student in students:
            if opportunity.minimum_gpa is not None and student.gpa is not None and student.gpa < opportunity.minimum_gpa:
                continue
            result = calculate_compatibility(student.gpa, opportunity.minimum_gpa, set(), required)
            if result["meets_minimum"]:
                scores[str(student.id)] = result["total"]
                eligible.append(student.id)
        opportunity_payload.append({
            "id": opportunity.id,
            "vacancies": opportunity.vacancies,
            "scores": scores,
            "eligible_student_ids": eligible,
        })
    return optimize_assignments(student_payload, opportunity_payload)


@app.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if claims.get("type") != "access":
            await websocket.close(code=4401)
            return
        user_id = int(claims["sub"])
    except (JWTError, KeyError, ValueError):
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        if not user or not user.is_active:
            await websocket.close(code=4403)
            return
        await ws_manager.connect(user_id, websocket)
        while True:
            payload = await websocket.receive_json()
            conversation_id = int(payload.get("conversation_id", 0))
            body = str(payload.get("body", "")).strip()
            if not body:
                continue
            participant = db.scalar(select(ConversationParticipant).where(
                ConversationParticipant.conversation_id == conversation_id,
                ConversationParticipant.user_id == user_id,
            ))
            if not participant:
                await websocket.send_json({"error": "No perteneces a esta conversación"})
                continue
            participants = db.scalars(select(ConversationParticipant).where(
                ConversationParticipant.conversation_id == conversation_id
            )).all()
            message = Message(conversation_id=conversation_id, sender_id=user_id, body=body)
            db.add(message)
            notify(db, user_id, "Nuevo mensaje", "Enviaste un mensaje.", "MESSAGE")
            for participant_row in participants:
                if participant_row.user_id != user_id:
                    notify(db, participant_row.user_id, "Nuevo mensaje", "Recibiste un mensaje nuevo.", "MESSAGE")
            db.commit()
            event = {"conversation_id": conversation_id, "sender_id": user_id,
                     "body": body, "created_at": datetime.now(timezone.utc).isoformat()}
            for participant_row in participants:
                await ws_manager.send(participant_row.user_id, event)
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
    finally:
        db.close()


UPLOAD_ROOT = os.getenv("UPLOAD_ROOT", os.path.join(os.getcwd(), "storage", "documents"))
ALLOWED_DOCUMENT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


@app.post("/api/documents")
async def upload_document(category: str, file: UploadFile = File(...),
                          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if category not in {"CV", "CERTIFICATE", "COMPANY_DOCUMENT", "EVIDENCE", "PORTFOLIO"}:
        raise HTTPException(422, "Categoría de documento inválida")
    if file.content_type not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(415, "Solo se permiten PDF, JPG y PNG")
    content = await file.read()
    if not content:
        raise HTTPException(422, "El archivo está vacío")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "El archivo supera 10 MB")

    os.makedirs(UPLOAD_ROOT, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ALLOWED_DOCUMENT_TYPES[file.content_type]}"
    stored_path = os.path.join(UPLOAD_ROOT, stored_name)
    with open(stored_path, "wb") as destination:
        destination.write(content)
    digest = hashlib.sha256(content).hexdigest()
    owner_type = "STUDENT" if user.role == "STUDENT" else "COMPANY" if user.role == "COMPANY" else "ADMIN"
    document = Document(owner_user_id=user.id, owner_type=owner_type,
                        category=category, original_name=os.path.basename(file.filename or "document"),
                        stored_name=stored_name, content_type=file.content_type,
                        size_bytes=len(content), sha256=digest)
    db.add(document)
    audit(db, user.id, "UPLOAD_DOCUMENT", "DOCUMENT", stored_name)
    db.commit()
    db.refresh(document)
    return {"id": document.id, "category": document.category,
            "original_name": document.original_name, "size_bytes": document.size_bytes,
            "sha256": document.sha256}


@app.get("/api/documents")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "ADMIN":
        rows = db.scalars(select(Document).where(Document.is_deleted.is_(False)).order_by(Document.created_at.desc())).all()
    else:
        rows = db.scalars(select(Document).where(
            Document.owner_user_id == user.id,
            Document.is_deleted.is_(False),
        ).order_by(Document.created_at.desc())).all()
    return [{"id": x.id, "category": x.category, "original_name": x.original_name,
             "content_type": x.content_type, "size_bytes": x.size_bytes,
             "sha256": x.sha256, "created_at": x.created_at} for x in rows]


@app.get("/api/documents/{document_id}")
def download_document(document_id: int, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document or document.is_deleted:
        raise HTTPException(404, "Documento no encontrado")
    allowed = user.role == "ADMIN" or document.owner_user_id == user.id
    if not allowed and user.role == "COMPANY":
        student = db.scalar(select(Student).where(Student.user_id == document.owner_user_id))
        if student:
            application = db.scalar(select(Application).join(Opportunity).join(Company).where(
                Application.student_id == student.id,
                Company.user_id == user.id,
            ))
            allowed = application is not None
    if not allowed:
        raise HTTPException(403, "No tienes acceso a este documento")
    path = os.path.join(UPLOAD_ROOT, document.stored_name)
    if not os.path.isfile(path):
        raise HTTPException(404, "Archivo no disponible")
    return FileResponse(path, media_type=document.content_type, filename=document.original_name)


@app.delete("/api/documents/{document_id}")
def delete_document(document_id: int, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document or document.is_deleted:
        raise HTTPException(404, "Documento no encontrado")
    if user.role != "ADMIN" and document.owner_user_id != user.id:
        raise HTTPException(403, "No puedes eliminar este documento")
    document.is_deleted = True
    audit(db, user.id, "DELETE_DOCUMENT", "DOCUMENT", str(document.id))
    db.commit()
    return {"id": document.id, "is_deleted": True}


@app.get("/api/me/applications/export/csv")
def export_applications_csv(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    rows = [] if not student else db.scalars(
        select(Application).where(Application.student_id == student.id).order_by(Application.created_at.desc())
    ).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Convocatoria", "Estado", "Compatibilidad", "Fecha"])
    for row in rows:
        writer.writerow([row.id, row.opportunity_id, row.status, f"{row.compatibility_score}%", row.created_at.isoformat()])
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=mis-postulaciones.csv"},
    )


@app.get("/api/me/applications/export/pdf")
def export_applications_pdf(user: User = Depends(require_role("STUDENT")), db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.user_id == user.id))
    rows = [] if not student else db.scalars(
        select(Application).where(Application.student_id == student.id).order_by(Application.created_at.desc())
    ).all()
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    pdf.setTitle("Historial de postulaciones - TalentMatch")
    pdf.drawString(72, 800, "TalentMatch - Historial de postulaciones")
    y = 760
    if not rows:
        pdf.drawString(72, y, "No existen postulaciones registradas.")
    for row in rows:
        if y < 80:
            pdf.showPage()
            y = 800
        pdf.drawString(72, y, f"Postulacion #{row.id} | Convocatoria {row.opportunity_id}")
        y -= 18
        pdf.drawString(72, y, f"Estado: {row.status} | Compatibilidad: {row.compatibility_score}%")
        y -= 30
    pdf.save()
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=mis-postulaciones.pdf"},
    )


@app.get("/api/admin/reports/export/xlsx")
def export_admin_reports_xlsx(user: User = Depends(require_role("ADMIN")), db: Session = Depends(get_db)):
    rows = db.scalars(select(Report).order_by(Report.created_at.desc())).all()
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Reportes"
    sheet.append(["ID", "Tipo objetivo", "ID objetivo", "Categoría", "Estado", "Descripción", "Resolución", "Fecha"])
    for row in rows:
        sheet.append([row.id, row.target_type, row.target_id, row.category, row.status,
                      row.description, row.resolution or "", row.created_at.isoformat()])
    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=reporte-administrativo.xlsx"},
    )
