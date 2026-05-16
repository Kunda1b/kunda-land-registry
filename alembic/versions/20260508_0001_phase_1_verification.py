"""phase 1 verification workflow

Revision ID: 20260508_0001
Revises:
Create Date: 2026-05-08
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry


revision: str = "20260508_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


agent_status = sa.Enum(
    "PENDING",
    "VERIFIED",
    "REJECTED",
    "SUSPENDED",
    name="agentverificationstatus",
)
verification_purpose = sa.Enum(
    "OWNERSHIP_CHECK",
    "BOUNDARY_CONFIRMATION",
    "DUE_DILIGENCE",
    "COLLATERAL_REVIEW",
    "TRANSFER_PRECHECK",
    name="verificationpurpose",
)
verification_request_status = sa.Enum(
    "SUBMITTED",
    "IN_REVIEW",
    "NEEDS_INFORMATION",
    "APPROVED",
    "REJECTED",
    name="verificationrequeststatus",
)


def upgrade() -> None:
    bind = op.get_bind()
    agent_status.create(bind, checkfirst=True)
    verification_purpose.create(bind, checkfirst=True)
    verification_request_status.create(bind, checkfirst=True)

    op.add_column("documents", sa.Column("entity_type", sa.String(), nullable=True))
    op.add_column("documents", sa.Column("original_name", sa.String(), nullable=True))
    op.add_column("documents", sa.Column("content_type", sa.String(), nullable=True))
    op.add_column("documents", sa.Column("size_bytes", sa.Integer(), nullable=True))
    op.create_index("ix_documents_entity_type", "documents", ["entity_type"], unique=False)

    op.create_table(
        "verification_agents",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("agency_name", sa.String(), nullable=True),
        sa.Column("license_number", sa.String(), nullable=False),
        sa.Column("national_id", sa.String(), nullable=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("status", agent_status, nullable=False),
        sa.Column("verification_notes", sa.String(), nullable=True),
        sa.Column("verified_by", sa.String(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_verification_agents_license_number", "verification_agents", ["license_number"], unique=True)
    op.create_index("ix_verification_agents_national_id", "verification_agents", ["national_id"], unique=False)
    op.create_index("ix_verification_agents_status", "verification_agents", ["status"], unique=False)

    op.create_table(
        "property_verification_requests",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("request_number", sa.String(), nullable=False),
        sa.Column("purpose", verification_purpose, nullable=False),
        sa.Column("status", verification_request_status, nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("requester_name", sa.String(), nullable=False),
        sa.Column("requester_contact", sa.JSON(), nullable=True),
        sa.Column("agent_id", sa.UUID(), nullable=True),
        sa.Column("parcel_id", sa.UUID(), nullable=True),
        sa.Column("lr_number", sa.String(), nullable=True),
        sa.Column("physical_address", sa.String(), nullable=True),
        sa.Column("region", sa.String(), nullable=True),
        sa.Column("jurisdiction_code", sa.String(), nullable=True),
        sa.Column("requested_boundary", Geometry(geometry_type="POLYGON", srid=4326), nullable=True),
        sa.Column("coordinate_system", sa.String(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("review_notes", sa.String(), nullable=True),
        sa.Column("reviewed_by", sa.String(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["agent_id"], ["verification_agents.id"]),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_property_verification_requests_request_number",
        "property_verification_requests",
        ["request_number"],
        unique=True,
    )
    op.create_index("ix_property_verification_requests_status", "property_verification_requests", ["status"], unique=False)
    op.create_index("ix_property_verification_requests_lr_number", "property_verification_requests", ["lr_number"], unique=False)
    op.create_index(
        "ix_property_verification_requests_jurisdiction_code",
        "property_verification_requests",
        ["jurisdiction_code"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_property_verification_requests_jurisdiction_code", table_name="property_verification_requests")
    op.drop_index("ix_property_verification_requests_lr_number", table_name="property_verification_requests")
    op.drop_index("ix_property_verification_requests_status", table_name="property_verification_requests")
    op.drop_index("ix_property_verification_requests_request_number", table_name="property_verification_requests")
    op.drop_table("property_verification_requests")

    op.drop_index("ix_verification_agents_status", table_name="verification_agents")
    op.drop_index("ix_verification_agents_national_id", table_name="verification_agents")
    op.drop_index("ix_verification_agents_license_number", table_name="verification_agents")
    op.drop_table("verification_agents")

    op.drop_index("ix_documents_entity_type", table_name="documents")
    op.drop_column("documents", "size_bytes")
    op.drop_column("documents", "content_type")
    op.drop_column("documents", "original_name")
    op.drop_column("documents", "entity_type")

    bind = op.get_bind()
    verification_request_status.drop(bind, checkfirst=True)
    verification_purpose.drop(bind, checkfirst=True)
    agent_status.drop(bind, checkfirst=True)
