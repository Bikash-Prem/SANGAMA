"""advance payment (simulated test money): an append-only ledger

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-16 10:00:00
"""
from alembic import op
import sqlalchemy as sa

from db import advance_triggers as triggers


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'advance_entries',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('order_id', sa.String(length=64), nullable=False),
        sa.Column('buyer_id', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=10), nullable=False),
        sa.Column('amount_paise', sa.Integer(), nullable=False),
        sa.Column('reference', sa.String(length=40), nullable=False),
        sa.Column('note', sa.String(length=160), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint("kind IN ('PAID','APPLIED','REFUNDED')", name='ck_advance_kind'),
        sa.CheckConstraint('amount_paise > 0', name='ck_advance_amount'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('order_id', 'kind', name='uq_advance_order_kind'),
    )
    op.create_index(op.f('ix_advance_entries_order_id'), 'advance_entries', ['order_id'], unique=False)
    op.create_index(op.f('ix_advance_entries_buyer_id'), 'advance_entries', ['buyer_id'], unique=False)
    for stmt in triggers.statements(op.get_bind().dialect.name):
        op.execute(stmt)


def downgrade() -> None:
    bind = op.get_bind()
    drops = triggers.PG_DROP if bind.dialect.name == 'postgresql' else triggers.SQLITE_DROP
    for stmt in drops:
        op.execute(stmt)
    op.drop_index(op.f('ix_advance_entries_buyer_id'), table_name='advance_entries')
    op.drop_index(op.f('ix_advance_entries_order_id'), table_name='advance_entries')
    op.drop_table('advance_entries')
