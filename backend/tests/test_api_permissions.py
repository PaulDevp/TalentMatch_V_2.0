import uuid
from datetime import datetime, timedelta
from sqlalchemy import select
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import Company, PasswordResetToken, RefreshToken, Student, User
from app.reset_admin_password import reset_admin_password
from app.security import create_access_token, verify_password


client = TestClient(app)


def register(role: str) -> dict:
    email = f"{role.lower()}-{uuid.uuid4().hex}@talentmatch.test"
    response = client.post("/api/auth/register", json={
        "email": email,
        "password": "ClaveSegura-2026",
        "full_name": f"Usuario {role}",
        "role": role,
    })
    assert response.status_code == 200
    return {**response.json(), "email": email}


def headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_student_cannot_access_admin_summary():
    auth = register("STUDENT")
    response = client.get("/api/admin/summary", headers=headers(auth["access_token"]))
    assert response.status_code == 403


def test_company_cannot_access_student_profile():
    auth = register("COMPANY")
    response = client.get("/api/me/student-profile", headers=headers(auth["access_token"]))
    assert response.status_code == 403


def test_student_profile_update_is_persisted():
    auth = register("STUDENT")
    response = client.patch("/api/me/student-profile", headers=headers(auth["access_token"]), json={
        "university": "Universidad Central",
        "career": "Ingeniería de Sistemas",
        "semester": 8,
        "gpa": 17.5,
        "location": "Lima",
        "presentation": "Perfil orientado a desarrollo.",
    })
    assert response.status_code == 200
    assert response.json()["profile_completion"] == 100


def test_logout_revokes_refresh_token():
    auth = register("STUDENT")
    response = client.post("/api/auth/logout", headers=headers(auth["access_token"]), json={
        "refresh_token": auth["refresh_token"],
    })
    assert response.status_code == 200
    assert response.json()["revoked"] == 1
    refresh = client.post("/api/auth/refresh", json={"refresh_token": auth["refresh_token"]})
    assert refresh.status_code == 401


def test_password_reset_flow_uses_server_token():
    auth = register("STUDENT")
    requested = client.post("/api/auth/password-reset/request", json={"email": auth["email"]})
    assert requested.status_code == 200
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == auth["email"]))
        reset = db.scalar(select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used.is_(False),
        ).order_by(PasswordResetToken.created_at.desc()))
        assert reset is not None
    finally:
        db.close()


def test_admin_password_reset_updates_password_and_revokes_refresh_tokens():
    email = f"admin-{uuid.uuid4().hex}@talentmatch.test"
    db = SessionLocal()
    try:
        admin = User(
            email=email,
            password_hash="old-hash",
            full_name="Test Admin",
            role="ADMIN",
        )
        db.add(admin)
        db.flush()
        refresh = RefreshToken(
            user_id=admin.id,
            token_hash=uuid.uuid4().hex,
            expires_at=datetime.utcnow() + timedelta(days=1),
        )
        db.add(refresh)
        db.commit()

        reset_admin_password(db, email, "NuevaClave-Segura-2026")

        db.refresh(admin)
        db.refresh(refresh)
        assert verify_password("NuevaClave-Segura-2026", admin.password_hash)
        assert refresh.revoked is True
    finally:
        db.close()


def test_admin_can_edit_and_suspend_user_with_audited_role_change():
    student = register("STUDENT")
    student_db = SessionLocal()
    admin_db = SessionLocal()
    try:
        student_user = student_db.scalar(select(User).where(User.email == student["email"]))
        student_refresh = student_db.scalar(select(RefreshToken).where(
            RefreshToken.user_id == student_user.id,
            RefreshToken.revoked.is_(False),
        ))
        admin = User(
            email=f"admin-{uuid.uuid4().hex}@talentmatch.test",
            password_hash="unused-hash",
            full_name="Test Admin",
            role="ADMIN",
        )
        admin_db.add(admin)
        admin_db.commit()
        token = create_access_token(admin)
        users_response = client.get("/api/admin/users", headers=headers(token))
        assert users_response.status_code == 200
        listed_ids = {item["id"] for item in users_response.json()}
        assert student_user.id in listed_ids
        assert admin.id in listed_ids

        response = client.patch(
            f"/api/admin/users/{student_user.id}/account",
            headers=headers(token),
            json={
                "email": f"updated-{uuid.uuid4().hex}@talentmatch.test",
                "full_name": "Nombre actualizado",
                "role": "COMPANY",
                "is_active": False,
                "reason": "Cambio solicitado por soporte",
            },
        )

        assert response.status_code == 200
        assert response.json()["full_name"] == "Nombre actualizado"
        assert response.json()["role"] == "COMPANY"
        assert response.json()["is_active"] is False
        student_db.refresh(student_refresh)
        assert student_refresh.revoked is True
        assert student_db.scalar(select(Company).where(
            Company.user_id == student_user.id
        )) is not None
        assert student_db.scalar(select(Student).where(
            Student.user_id == student_user.id
        )) is not None
        login = client.post("/api/auth/login", json={
            "email": response.json()["email"],
            "password": "ClaveSegura-2026",
        })
        assert login.status_code == 401
        assert login.json()["detail"] == "Usuario inactivo"
    finally:
        student_db.close()
        admin_db.close()


def test_admin_cannot_change_own_role_or_deactivate_last_admin():
    db = SessionLocal()
    try:
        admin = User(
            email=f"admin-{uuid.uuid4().hex}@talentmatch.test",
            password_hash="unused-hash",
            full_name="Test Admin",
            role="ADMIN",
        )
        db.add(admin)
        db.commit()
        token = create_access_token(admin)

        response = client.patch(
            f"/api/admin/users/{admin.id}/account",
            headers=headers(token),
            json={
                "role": "STUDENT",
                "is_active": False,
                "reason": "Prueba de protección",
            },
        )

        assert response.status_code == 403
    finally:
        db.close()
