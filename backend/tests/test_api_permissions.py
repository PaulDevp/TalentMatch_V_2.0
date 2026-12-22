import uuid
from sqlalchemy import select
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import PasswordResetToken, User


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
