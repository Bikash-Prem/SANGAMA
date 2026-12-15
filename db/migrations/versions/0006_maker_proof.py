"""maker proof: work photos and an ID photo (encrypted, deleted after the decision); reference fields

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-15 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('maker_profiles', sa.Column('credential_ref', sa.String(length=60), nullable=False, server_default=''))
    op.add_column('maker_profiles', sa.Column('reference_person', sa.String(length=80), nullable=False, server_default=''))
    op.add_column('maker_profiles', sa.Column('id_type', sa.String(length=16), nullable=True))
    op.create_table(
        'maker_proofs',
        sa.Column('proof_id', sa.String(length=64), nullable=False),
        sa.Column('profile_id', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=6), nullable=False),
        sa.Column('content_type', sa.String(length=32), nullable=False),
        sa.Column('data', sa.Text(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint("kind IN ('WORK','ID')", name='ck_proof_kind'),
        sa.ForeignKeyConstraint(['profile_id'], ['maker_profiles.profile_id']),
        sa.PrimaryKeyConstraint('proof_id'),
    )
    op.create_index(op.f('ix_maker_proofs_profile_id'), 'maker_proofs', ['profile_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_maker_proofs_profile_id'), table_name='maker_proofs')
    op.drop_table('maker_proofs')
    op.drop_column('maker_profiles', 'id_type')
    op.drop_column('maker_profiles', 'reference_person')
    op.drop_column('maker_profiles', 'credential_ref')
