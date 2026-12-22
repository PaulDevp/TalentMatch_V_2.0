"""Initial TalentMatch schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-21
"""

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.database import Base, engine
    import app.models
    Base.metadata.create_all(bind=engine)


def downgrade() -> None:
    from app.database import Base, engine
    Base.metadata.drop_all(bind=engine)
