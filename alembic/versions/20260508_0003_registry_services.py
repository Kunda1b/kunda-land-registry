"""registry service facade models

Revision ID: 20260508_0003
Revises: 20260508_0002
Create Date: 2026-05-08
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260508_0003"
down_revision: Union[str, None] = "20260508_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


land_charge_type = sa.Enum(
    "MORTGAGE",
    "CAVEAT",
    "LIEN",
    "RESTRICTION",
    "EASEMENT",
    "COURT_ORDER",
    name="landchargetype",
)
land_charge_status = sa.Enum(
    "ACTIVE",
    "DISCHARGED",
    "EXPIRED",
    "CANCELLED",
    name="landchargestatus",
)
official_document_type = sa.Enum(
    "TITLE_REGISTER",
    "TITLE_PLAN",
    "DEED_COPY",
    "CHARGE_REGISTER",
    "OWNERSHIP_HISTORY",
    name="officialdocumenttype",
)
official_document_order_status = sa.Enum(
    "REQUESTED",
    "READY",
    "FULFILLED",
    "CANCELLED",
    name="officialdocumentorderstatus",
)
notification_channel = sa.Enum(
    "WEBHOOK",
    "EMAIL",
    name="notificationchannel",
)


def upgrade() -> None:
    bind = op.get_bind()
    land_charge_type.create(bind, checkfirst=True)
    land_charge_status.create(bind, checkfirst=True)
    official_document_type.create(bind, checkfirst=True)
    official_document_order_status.create(bind, checkfirst=True)
    notification_channel.create(bind, checkfirst=True)

    op.create_table(
        "land_charges",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("parcel_id", sa.UUID(), nullable=False),
        sa.Column("title_id", sa.UUID(), nullable=True),
        sa.Column("charge_number", sa.String(), nullable=False),
        sa.Column("charge_type", land_charge_type, nullable=False),
        sa.Column("status", land_charge_status, nullable=False),
        sa.Column("creditor_name", sa.String(), nullable=True),
        sa.Column("debtor_name", sa.String(), nullable=True),
        sa.Column("amount", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(), nullable=False),
        sa.Column("registration_date", sa.Date(), nullable=False),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("priority_notice", sa.String(), nullable=True),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.ForeignKeyConstraint(["title_id"], ["titles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_land_charges_charge_number", "land_charges", ["charge_number"], unique=True)
    op.create_index("ix_land_charges_charge_type", "land_charges", ["charge_type"], unique=False)
    op.create_index("ix_land_charges_creditor_name", "land_charges", ["creditor_name"], unique=False)
    op.create_index("ix_land_charges_debtor_name", "land_charges", ["debtor_name"], unique=False)
    op.create_index("ix_land_charges_parcel_id", "land_charges", ["parcel_id"], unique=False)
    op.create_index("ix_land_charges_status", "land_charges", ["status"], unique=False)
    op.create_index("ix_land_charges_title_id", "land_charges", ["title_id"], unique=False)

    op.create_table(
        "official_document_orders",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("order_number", sa.String(), nullable=False),
        sa.Column("document_type", official_document_type, nullable=False),
        sa.Column("parcel_id", sa.UUID(), nullable=True),
        sa.Column("title_id", sa.UUID(), nullable=True),
        sa.Column("requester_name", sa.String(), nullable=False),
        sa.Column("requester_contact", sa.JSON(), nullable=True),
        sa.Column("status", official_document_order_status, nullable=False),
        sa.Column("fee_amount", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=True),
        sa.Column("access_url", sa.String(), nullable=True),
        sa.Column("access_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.ForeignKeyConstraint(["title_id"], ["titles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_official_document_orders_document_type", "official_document_orders", ["document_type"], unique=False)
    op.create_index("ix_official_document_orders_order_number", "official_document_orders", ["order_number"], unique=True)
    op.create_index("ix_official_document_orders_parcel_id", "official_document_orders", ["parcel_id"], unique=False)
    op.create_index("ix_official_document_orders_status", "official_document_orders", ["status"], unique=False)
    op.create_index("ix_official_document_orders_title_id", "official_document_orders", ["title_id"], unique=False)

    op.create_table(
        "registry_notification_subscriptions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("subscriber_name", sa.String(), nullable=False),
        sa.Column("channel", notification_channel, nullable=False),
        sa.Column("target_url", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("secret", sa.String(), nullable=True),
        sa.Column("events", sa.JSON(), nullable=False),
        sa.Column("parcel_id", sa.UUID(), nullable=True),
        sa.Column("title_id", sa.UUID(), nullable=True),
        sa.Column("lr_number", sa.String(), nullable=True),
        sa.Column("description_query", sa.String(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["parcel_id"], ["parcels.id"]),
        sa.ForeignKeyConstraint(["title_id"], ["titles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_registry_notification_subscriptions_is_active", "registry_notification_subscriptions", ["is_active"], unique=False)
    op.create_index("ix_registry_notification_subscriptions_lr_number", "registry_notification_subscriptions", ["lr_number"], unique=False)
    op.create_index("ix_registry_notification_subscriptions_parcel_id", "registry_notification_subscriptions", ["parcel_id"], unique=False)
    op.create_index("ix_registry_notification_subscriptions_title_id", "registry_notification_subscriptions", ["title_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_registry_notification_subscriptions_title_id", table_name="registry_notification_subscriptions")
    op.drop_index("ix_registry_notification_subscriptions_parcel_id", table_name="registry_notification_subscriptions")
    op.drop_index("ix_registry_notification_subscriptions_lr_number", table_name="registry_notification_subscriptions")
    op.drop_index("ix_registry_notification_subscriptions_is_active", table_name="registry_notification_subscriptions")
    op.drop_table("registry_notification_subscriptions")

    op.drop_index("ix_official_document_orders_title_id", table_name="official_document_orders")
    op.drop_index("ix_official_document_orders_status", table_name="official_document_orders")
    op.drop_index("ix_official_document_orders_parcel_id", table_name="official_document_orders")
    op.drop_index("ix_official_document_orders_order_number", table_name="official_document_orders")
    op.drop_index("ix_official_document_orders_document_type", table_name="official_document_orders")
    op.drop_table("official_document_orders")

    op.drop_index("ix_land_charges_title_id", table_name="land_charges")
    op.drop_index("ix_land_charges_status", table_name="land_charges")
    op.drop_index("ix_land_charges_parcel_id", table_name="land_charges")
    op.drop_index("ix_land_charges_debtor_name", table_name="land_charges")
    op.drop_index("ix_land_charges_creditor_name", table_name="land_charges")
    op.drop_index("ix_land_charges_charge_type", table_name="land_charges")
    op.drop_index("ix_land_charges_charge_number", table_name="land_charges")
    op.drop_table("land_charges")

    bind = op.get_bind()
    notification_channel.drop(bind, checkfirst=True)
    official_document_order_status.drop(bind, checkfirst=True)
    official_document_type.drop(bind, checkfirst=True)
    land_charge_status.drop(bind, checkfirst=True)
    land_charge_type.drop(bind, checkfirst=True)
