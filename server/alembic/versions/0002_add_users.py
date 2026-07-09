"""add users and scope api keys to users

Revision ID: 0002_add_users
Revises: 0001_create_tables
Create Date: 2026-07-09 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_add_users"
down_revision = "0001_create_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
        )
        op.create_index("ix_users_email", "users", ["email"], unique=True)

    if "api_keys" in tables:
        columns = {col["name"] for col in inspector.get_columns("api_keys")}
        if "user_id" not in columns:
            # Existing keys cannot be mapped to users; recreate scoped tables.
            if "request_logs" in tables:
                op.drop_index("ix_request_logs_api_key_id", table_name="request_logs")
                op.drop_index("ix_request_logs_timestamp", table_name="request_logs")
                op.drop_table("request_logs")
            op.drop_table("api_keys")

            op.create_table(
                "api_keys",
                sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
                sa.Column(
                    "user_id",
                    postgresql.UUID(as_uuid=True),
                    sa.ForeignKey("users.id"),
                    nullable=False,
                ),
                sa.Column("name", sa.String(length=255), nullable=False),
                sa.Column("hashed_key", sa.String(length=64), nullable=False),
                sa.Column("salt", sa.String(length=64), nullable=False),
                sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
                sa.Column(
                    "created_at",
                    sa.DateTime(timezone=True),
                    server_default=sa.text("now()"),
                    nullable=False,
                ),
                sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            )
            op.create_index("ix_api_keys_user_id", "api_keys", ["user_id"])

            op.create_table(
                "request_logs",
                sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
                sa.Column("path", sa.String(length=255), nullable=False),
                sa.Column("method", sa.String(length=10), nullable=False),
                sa.Column("status_code", sa.Integer(), nullable=False),
                sa.Column("response_ms", sa.Integer(), nullable=False),
                sa.Column(
                    "timestamp",
                    sa.DateTime(timezone=True),
                    server_default=sa.text("now()"),
                    nullable=False,
                ),
                sa.Column(
                    "api_key_id",
                    postgresql.UUID(as_uuid=True),
                    sa.ForeignKey("api_keys.id"),
                    nullable=True,
                ),
            )
            op.create_index("ix_request_logs_timestamp", "request_logs", ["timestamp"])
            op.create_index("ix_request_logs_api_key_id", "request_logs", ["api_key_id"])


def downgrade() -> None:
    pass
