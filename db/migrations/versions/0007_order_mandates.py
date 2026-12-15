"""order mandates: one maker's agreement per order, versioned, terms fixed by database triggers

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-15 12:00:00
"""
from alembic import op
import sqlalchemy as sa

from db import order_mandate_triggers as triggers


revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'order_mandates',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('order_id', sa.String(length=64), nullable=False),
        sa.Column('maker_id', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.Column('terms_json', sa.JSON(), nullable=False),
        sa.Column('private_enc', sa.Text(), nullable=False),
        sa.Column('terms_hash', sa.String(length=64), nullable=False),
        sa.Column('created_by', sa.String(length=80), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.Column('expires_at', sa.String(length=32), nullable=False),
        sa.Column('readback_at', sa.String(length=32), nullable=True),
        sa.Column('signed_at', sa.String(length=32), nullable=True),
        sa.Column('signature', sa.String(length=64), nullable=False),
        sa.Column('signature_method', sa.String(length=40), nullable=False),
        sa.Column('declined_reason', sa.String(length=40), nullable=False),
        sa.Column('status_note', sa.String(length=200), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT','SENT','SIGNED','DECLINED','EXPIRED','SUPERSEDED','WITHDRAWN')", name='ck_order_mandate_status'),
        sa.CheckConstraint('version >= 1', name='ck_order_mandate_version'),
        sa.ForeignKeyConstraint(['maker_id'], ['makers.maker_id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('order_id', 'maker_id', 'version', name='uq_order_mandate_version'),
    )
    op.create_index(op.f('ix_order_mandates_order_id'), 'order_mandates', ['order_id'], unique=False)
    op.create_index('ix_order_mandates_maker_status', 'order_mandates', ['maker_id', 'status'], unique=False)
    op.create_index('ix_order_mandates_order_status', 'order_mandates', ['order_id', 'status'], unique=False)
    op.create_table(
        'order_mandate_messages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('mandate_id', sa.String(length=64), nullable=False),
        sa.Column('sender', sa.String(length=80), nullable=False),
        sa.Column('text', sa.String(length=500), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(['mandate_id'], ['order_mandates.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_order_mandate_messages_mandate_id'), 'order_mandate_messages', ['mandate_id'], unique=False)
    for stmt in triggers.statements(op.get_bind().dialect.name):
        op.execute(stmt)


def downgrade() -> None:
    bind = op.get_bind()
    drops = triggers.PG_DROP if bind.dialect.name == 'postgresql' else triggers.SQLITE_DROP
    for stmt in drops:
        op.execute(stmt)
    op.drop_index(op.f('ix_order_mandate_messages_mandate_id'), table_name='order_mandate_messages')
    op.drop_table('order_mandate_messages')
    op.drop_index('ix_order_mandates_order_status', table_name='order_mandates')
    op.drop_index('ix_order_mandates_maker_status', table_name='order_mandates')
    op.drop_index(op.f('ix_order_mandates_order_id'), table_name='order_mandates')
    op.drop_table('order_mandates')
