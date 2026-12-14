"""shop: products and cash-on-delivery shop orders (additive)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'products',
        sa.Column('product_id', sa.String(length=64), nullable=False),
        sa.Column('title', sa.String(length=160), nullable=False),
        sa.Column('category', sa.String(length=40), nullable=False),
        sa.Column('craft_id', sa.String(length=40), nullable=False),
        sa.Column('cluster_id', sa.String(length=40), nullable=False),
        sa.Column('price_paise', sa.Integer(), nullable=False),
        sa.Column('mrp_paise', sa.Integer(), nullable=True),
        sa.Column('images', sa.JSON(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('highlights', sa.JSON(), nullable=False),
        sa.Column('stock', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint('price_paise > 0', name='ck_product_price'),
        sa.CheckConstraint('stock >= 0', name='ck_product_stock'),
        sa.ForeignKeyConstraint(['craft_id'], ['crafts.craft_id']),
        sa.ForeignKeyConstraint(['cluster_id'], ['clusters.cluster_id']),
        sa.PrimaryKeyConstraint('product_id'),
    )
    op.create_index(op.f('ix_products_category'), 'products', ['category'], unique=False)
    op.create_index(op.f('ix_products_craft_id'), 'products', ['craft_id'], unique=False)
    op.create_index(op.f('ix_products_cluster_id'), 'products', ['cluster_id'], unique=False)
    op.create_table(
        'shop_orders',
        sa.Column('order_id', sa.String(length=64), nullable=False),
        sa.Column('buyer_id', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('payment', sa.String(length=16), nullable=False),
        sa.Column('items', sa.JSON(), nullable=False),
        sa.Column('total_paise', sa.Integer(), nullable=False),
        sa.Column('address', sa.Text(), nullable=False),
        sa.Column('history', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.String(length=32), nullable=False),
        sa.Column('updated_at', sa.String(length=32), nullable=False),
        sa.CheckConstraint('total_paise > 0', name='ck_shop_total'),
        sa.CheckConstraint("payment IN ('COD')", name='ck_shop_payment'),
        sa.CheckConstraint("status IN ('PLACED','PACKED','SHIPPED','OUT_FOR_DELIVERY','DELIVERED','CANCELLED')",
                           name='ck_shop_status'),
        sa.PrimaryKeyConstraint('order_id'),
    )
    op.create_index(op.f('ix_shop_orders_buyer_id'), 'shop_orders', ['buyer_id'], unique=False)
    op.create_index(op.f('ix_shop_orders_created_at'), 'shop_orders', ['created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_shop_orders_created_at'), table_name='shop_orders')
    op.drop_index(op.f('ix_shop_orders_buyer_id'), table_name='shop_orders')
    op.drop_table('shop_orders')
    op.drop_index(op.f('ix_products_cluster_id'), table_name='products')
    op.drop_index(op.f('ix_products_craft_id'), table_name='products')
    op.drop_index(op.f('ix_products_category'), table_name='products')
    op.drop_table('products')
