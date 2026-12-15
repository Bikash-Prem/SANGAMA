"""sell on SANGAMA: maker profiles, consents, verifications, listings, versions, photos, notifications

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-15 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'maker_profiles',
        sa.Column('profile_id', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('maker_id', sa.String(length=64), nullable=True),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('step', sa.Integer(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('village', sa.String(length=80), nullable=False),
        sa.Column('cluster_id', sa.String(length=40), nullable=True),
        sa.Column('craft_id', sa.String(length=40), nullable=True),
        sa.Column('years', sa.Integer(), nullable=True),
        sa.Column('language', sa.String(length=16), nullable=False),
        sa.Column('weekly_capacity', sa.Integer(), nullable=True),
        sa.Column('story', sa.Text(), nullable=False),
        sa.Column('status_reason', sa.Text(), nullable=False),
        sa.Column('submitted_at', sa.String(length=32), nullable=True),
        sa.Column('decided_at', sa.String(length=32), nullable=True),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT','SUBMITTED','VERIFIED','REJECTED','SUSPENDED')", name='ck_profile_status'),
        sa.CheckConstraint('weekly_capacity IS NULL OR weekly_capacity > 0', name='ck_profile_weekly'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('profile_id'),
        sa.UniqueConstraint('user_id'),
    )
    op.create_index(op.f('ix_maker_profiles_maker_id'), 'maker_profiles', ['maker_id'], unique=False)
    op.create_index(op.f('ix_maker_profiles_status'), 'maker_profiles', ['status'], unique=False)
    op.create_index(op.f('ix_maker_profiles_cluster_id'), 'maker_profiles', ['cluster_id'], unique=False)
    op.create_table(
        'maker_consents',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('profile_id', sa.String(length=64), nullable=False),
        sa.Column('item', sa.String(length=24), nullable=False),
        sa.Column('granted', sa.Boolean(), nullable=False),
        sa.Column('at', sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(['profile_id'], ['maker_profiles.profile_id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_maker_consents_profile_id'), 'maker_consents', ['profile_id'], unique=False)
    op.create_table(
        'maker_verifications',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('profile_id', sa.String(length=64), nullable=False),
        sa.Column('decision', sa.String(length=16), nullable=False),
        sa.Column('checklist', sa.JSON(), nullable=False),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('by', sa.String(length=80), nullable=False),
        sa.Column('at', sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(['profile_id'], ['maker_profiles.profile_id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_maker_verifications_profile_id'), 'maker_verifications', ['profile_id'], unique=False)
    op.create_table(
        'listings',
        sa.Column('listing_id', sa.String(length=64), nullable=False),
        sa.Column('maker_id', sa.String(length=64), nullable=False),
        sa.Column('design_class', sa.String(length=80), nullable=False),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('craft_id', sa.String(length=40), nullable=False),
        sa.Column('cluster_id', sa.String(length=40), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('materials', sa.String(length=200), nullable=False),
        sa.Column('size', sa.String(length=120), nullable=False),
        sa.Column('lead_time_days', sa.Integer(), nullable=False),
        sa.Column('min_order', sa.Integer(), nullable=False),
        sa.Column('mode', sa.String(length=8), nullable=False),
        sa.Column('capacity_per_week', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('status_reason', sa.Text(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint("status IN ('DRAFT','PENDING_REVIEW','LIVE','PAUSED','REJECTED','ARCHIVED')", name='ck_listing_status'),
        sa.CheckConstraint("mode IN ('READY','MTO')", name='ck_listing_mode'),
        sa.CheckConstraint('lead_time_days >= 0 AND min_order >= 1', name='ck_listing_numbers'),
        sa.ForeignKeyConstraint(['maker_id'], ['makers.maker_id']),
        sa.ForeignKeyConstraint(['design_class'], ['designs.design_class']),
        sa.ForeignKeyConstraint(['craft_id'], ['crafts.craft_id']),
        sa.ForeignKeyConstraint(['cluster_id'], ['clusters.cluster_id']),
        sa.PrimaryKeyConstraint('listing_id'),
        sa.UniqueConstraint('design_class'),
    )
    op.create_index(op.f('ix_listings_maker_id'), 'listings', ['maker_id'], unique=False)
    op.create_index(op.f('ix_listings_cluster_id'), 'listings', ['cluster_id'], unique=False)
    op.create_index(op.f('ix_listings_status'), 'listings', ['status'], unique=False)
    op.create_table(
        'listing_versions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('listing_id', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('qty', sa.Integer(), nullable=False),
        sa.Column('ready_by', sa.Date(), nullable=True),
        sa.Column('floor_paise', sa.Text(), nullable=False),
        sa.Column('mandate_id', sa.String(length=64), nullable=False),
        sa.Column('superseded', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint('qty > 0', name='ck_lv_qty'),
        sa.ForeignKeyConstraint(['listing_id'], ['listings.listing_id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_listing_versions_listing_id'), 'listing_versions', ['listing_id'], unique=False)
    op.create_table(
        'listing_photos',
        sa.Column('photo_id', sa.String(length=64), nullable=False),
        sa.Column('listing_id', sa.String(length=64), nullable=True),
        sa.Column('owner_maker_id', sa.String(length=64), nullable=False),
        sa.Column('content_type', sa.String(length=32), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name='ck_lphoto_status'),
        sa.ForeignKeyConstraint(['listing_id'], ['listings.listing_id']),
        sa.PrimaryKeyConstraint('photo_id'),
    )
    op.create_index(op.f('ix_listing_photos_listing_id'), 'listing_photos', ['listing_id'], unique=False)
    op.create_index(op.f('ix_listing_photos_owner_maker_id'), 'listing_photos', ['owner_maker_id'], unique=False)
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=False),
        sa.Column('kind', sa.String(length=32), nullable=False),
        sa.Column('text', sa.String(length=300), nullable=False),
        sa.Column('link', sa.String(length=120), nullable=False),
        sa.Column('read', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_notifications_user_id'), 'notifications', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_notifications_user_id'), table_name='notifications')
    op.drop_table('notifications')
    op.drop_index(op.f('ix_listing_photos_owner_maker_id'), table_name='listing_photos')
    op.drop_index(op.f('ix_listing_photos_listing_id'), table_name='listing_photos')
    op.drop_table('listing_photos')
    op.drop_index(op.f('ix_listing_versions_listing_id'), table_name='listing_versions')
    op.drop_table('listing_versions')
    op.drop_index(op.f('ix_listings_status'), table_name='listings')
    op.drop_index(op.f('ix_listings_cluster_id'), table_name='listings')
    op.drop_index(op.f('ix_listings_maker_id'), table_name='listings')
    op.drop_table('listings')
    op.drop_index(op.f('ix_maker_verifications_profile_id'), table_name='maker_verifications')
    op.drop_table('maker_verifications')
    op.drop_index(op.f('ix_maker_consents_profile_id'), table_name='maker_consents')
    op.drop_table('maker_consents')
    op.drop_index(op.f('ix_maker_profiles_cluster_id'), table_name='maker_profiles')
    op.drop_index(op.f('ix_maker_profiles_status'), table_name='maker_profiles')
    op.drop_index(op.f('ix_maker_profiles_maker_id'), table_name='maker_profiles')
    op.drop_table('maker_profiles')
