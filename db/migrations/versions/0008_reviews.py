"""product reviews: verified-order reviews, edit history, reports, photos

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-15 18:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'reviews',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('product_id', sa.String(length=64), nullable=False),
        sa.Column('order_id', sa.String(length=64), nullable=False),
        sa.Column('buyer_id', sa.String(length=64), nullable=False),
        sa.Column('stars', sa.Integer(), nullable=False),
        sa.Column('text', sa.String(length=1000), nullable=False),
        sa.Column('tags', sa.JSON(), nullable=False),
        sa.Column('photos', sa.JSON(), nullable=False),
        sa.Column('photo_consent', sa.Boolean(), nullable=False),
        sa.Column('label', sa.String(length=80), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('hold_reason', sa.String(length=160), nullable=False),
        sa.Column('is_demo', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.Column('edited_at', sa.String(length=32), nullable=True),
        sa.Column('reply_text', sa.String(length=500), nullable=False),
        sa.Column('replied_at', sa.String(length=32), nullable=True),
        sa.Column('replied_by', sa.String(length=80), nullable=False),
        sa.CheckConstraint('stars BETWEEN 1 AND 5', name='ck_review_stars'),
        sa.CheckConstraint("status IN ('PUBLISHED','HELD','HIDDEN','DELETED')", name='ck_review_status'),
        sa.ForeignKeyConstraint(['order_id'], ['shop_orders.order_id']),
        sa.ForeignKeyConstraint(['product_id'], ['products.product_id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('order_id', 'product_id', name='uq_review_order_product'),
    )
    op.create_index(op.f('ix_reviews_product_id'), 'reviews', ['product_id'], unique=False)
    op.create_index(op.f('ix_reviews_buyer_id'), 'reviews', ['buyer_id'], unique=False)
    op.create_index('ix_reviews_product_status', 'reviews', ['product_id', 'status'], unique=False)
    op.create_table(
        'review_edits',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('review_id', sa.String(length=64), nullable=False),
        sa.Column('stars', sa.Integer(), nullable=False),
        sa.Column('text', sa.String(length=1000), nullable=False),
        sa.Column('tags', sa.JSON(), nullable=False),
        sa.Column('edited_at', sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(['review_id'], ['reviews.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_review_edits_review_id'), 'review_edits', ['review_id'], unique=False)
    op.create_table(
        'review_reports',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('review_id', sa.String(length=64), nullable=False),
        sa.Column('reporter', sa.String(length=80), nullable=False),
        sa.Column('reason', sa.String(length=40), nullable=False),
        sa.Column('note', sa.String(length=300), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.Column('resolved', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['review_id'], ['reviews.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('review_id', 'reporter', name='uq_review_report_once'),
    )
    op.create_index(op.f('ix_review_reports_review_id'), 'review_reports', ['review_id'], unique=False)
    op.create_table(
        'review_photos',
        sa.Column('photo_id', sa.String(length=64), nullable=False),
        sa.Column('owner', sa.String(length=64), nullable=False),
        sa.Column('review_id', sa.String(length=64), nullable=True),
        sa.Column('content_type', sa.String(length=32), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint('photo_id'),
    )
    op.create_index(op.f('ix_review_photos_owner'), 'review_photos', ['owner'], unique=False)
    op.create_index(op.f('ix_review_photos_review_id'), 'review_photos', ['review_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_review_photos_review_id'), table_name='review_photos')
    op.drop_index(op.f('ix_review_photos_owner'), table_name='review_photos')
    op.drop_table('review_photos')
    op.drop_index(op.f('ix_review_reports_review_id'), table_name='review_reports')
    op.drop_table('review_reports')
    op.drop_index(op.f('ix_review_edits_review_id'), table_name='review_edits')
    op.drop_table('review_edits')
    op.drop_index('ix_reviews_product_status', table_name='reviews')
    op.drop_index(op.f('ix_reviews_buyer_id'), table_name='reviews')
    op.drop_index(op.f('ix_reviews_product_id'), table_name='reviews')
    op.drop_table('reviews')
