"""sellers: products carry their seller; uploaded product photos (additive)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('products', sa.Column('seller_id', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_products_seller_id'), 'products', ['seller_id'], unique=False)
    op.create_table(
        'product_photos',
        sa.Column('photo_id', sa.String(length=64), nullable=False),
        sa.Column('owner', sa.String(length=80), nullable=False),
        sa.Column('content_type', sa.String(length=32), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint('photo_id'),
    )
    op.create_index(op.f('ix_product_photos_owner'), 'product_photos', ['owner'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_product_photos_owner'), table_name='product_photos')
    op.drop_table('product_photos')
    op.drop_index(op.f('ix_products_seller_id'), table_name='products')
    op.drop_column('products', 'seller_id')
