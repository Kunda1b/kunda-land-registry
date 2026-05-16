"""phase 2 risk, boundary drawing, and ownership history

Revision ID: 20260508_0002
Revises: 20260508_0001
Create Date: 2026-05-08
"""

from typing import Sequence, Union

from alembic import op
from geoalchemy2 import Geometry
import sqlalchemy as sa


revision: str = "20260508_0002"
down_revision: Union[str, None] = "20260508_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


boundary_drawing_status = sa.Enum(
    "DRAFT",
    "SUBMITTED",
    "ACCEPTED",
    "REJECTED",
    name="boundarydrawingstatus",
)
fraud_risk_level = sa.Enum(
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
    name="fraudrisklevel",
)
fraud_case_status = sa.Enum(
    "OPEN",
    "ESCALATED",
    "DISMISSED",
    "RESOLVED",
    name="fraudcasestatus",
)


def upgrade() -> None:
    bind = op.get_bind()
    boundary_drawing_status.create(bind, checkfirst=True)
    fraud_risk_level.create(bind, checkfirst=True)
    fraud_case_status.create(bind, checkfirst=True)

    op.create_table(
        "ownership_history",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("parcel_id", sa.UUID(), nullable=False),
        sa.Column("owner_id", sa.UUID(), nullable=False),
        sa.Column("title_id", sa.UUID(), nullable=True),
        sa.Column("ownership_share", sa.String(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("instrument_number", sa.String(), nullable=True),
        sa.Column("change_reason", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["owners.id"]),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.ForeignKeyConstraint(["title_id"], ["titles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ownership_history_instrument_number", "ownership_history", ["instrument_number"], unique=False)
    op.create_index("ix_ownership_history_owner_id", "ownership_history", ["owner_id"], unique=False)
    op.create_index("ix_ownership_history_parcel_id", "ownership_history", ["parcel_id"], unique=False)
    op.create_index("ix_ownership_history_title_id", "ownership_history", ["title_id"], unique=False)

    op.create_table(
        "parcel_boundary_drawings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("parcel_id", sa.UUID(), nullable=True),
        sa.Column("verification_request_id", sa.UUID(), nullable=True),
        sa.Column("boundary", Geometry(geometry_type="POLYGON", srid=4326), nullable=False),
        sa.Column("coordinate_system", sa.String(), nullable=False),
        sa.Column("drawn_by", sa.String(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("status", boundary_drawing_status, nullable=False),
        sa.Column("validation_summary", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.ForeignKeyConstraint(["verification_request_id"], ["property_verification_requests.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_parcel_boundary_drawings_parcel_id", "parcel_boundary_drawings", ["parcel_id"], unique=False)
    op.create_index(
        "ix_parcel_boundary_drawings_verification_request_id",
        "parcel_boundary_drawings",
        ["verification_request_id"],
        unique=False,
    )
    op.create_index("ix_parcel_boundary_drawings_status", "parcel_boundary_drawings", ["status"], unique=False)

    op.create_table(
        "verification_scores",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("verification_request_id", sa.UUID(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("risk_level", fraud_risk_level, nullable=False),
        sa.Column("factors", sa.JSON(), nullable=False),
        sa.Column("fraud_signals", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["verification_request_id"], ["property_verification_requests.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_verification_scores_risk_level", "verification_scores", ["risk_level"], unique=False)
    op.create_index(
        "ix_verification_scores_verification_request_id",
        "verification_scores",
        ["verification_request_id"],
        unique=False,
    )

    op.create_table(
        "fraud_detection_cases",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("verification_request_id", sa.UUID(), nullable=False),
        sa.Column("risk_level", fraud_risk_level, nullable=False),
        sa.Column("status", fraud_case_status, nullable=False),
        sa.Column("signals", sa.JSON(), nullable=False),
        sa.Column("score_impact", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["verification_request_id"], ["property_verification_requests.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fraud_detection_cases_risk_level", "fraud_detection_cases", ["risk_level"], unique=False)
    op.create_index("ix_fraud_detection_cases_status", "fraud_detection_cases", ["status"], unique=False)
    op.create_index(
        "ix_fraud_detection_cases_verification_request_id",
        "fraud_detection_cases",
        ["verification_request_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_fraud_detection_cases_verification_request_id", table_name="fraud_detection_cases")
    op.drop_index("ix_fraud_detection_cases_status", table_name="fraud_detection_cases")
    op.drop_index("ix_fraud_detection_cases_risk_level", table_name="fraud_detection_cases")
    op.drop_table("fraud_detection_cases")

    op.drop_index("ix_verification_scores_verification_request_id", table_name="verification_scores")
    op.drop_index("ix_verification_scores_risk_level", table_name="verification_scores")
    op.drop_table("verification_scores")

    op.drop_index("ix_parcel_boundary_drawings_status", table_name="parcel_boundary_drawings")
    op.drop_index("ix_parcel_boundary_drawings_verification_request_id", table_name="parcel_boundary_drawings")
    op.drop_index("ix_parcel_boundary_drawings_parcel_id", table_name="parcel_boundary_drawings")
    op.drop_table("parcel_boundary_drawings")

    op.drop_index("ix_ownership_history_title_id", table_name="ownership_history")
    op.drop_index("ix_ownership_history_parcel_id", table_name="ownership_history")
    op.drop_index("ix_ownership_history_owner_id", table_name="ownership_history")
    op.drop_index("ix_ownership_history_instrument_number", table_name="ownership_history")
    op.drop_table("ownership_history")

    bind = op.get_bind()
    fraud_case_status.drop(bind, checkfirst=True)
    fraud_risk_level.drop(bind, checkfirst=True)
    boundary_drawing_status.drop(bind, checkfirst=True)
