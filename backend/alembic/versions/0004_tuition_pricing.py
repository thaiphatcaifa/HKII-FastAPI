"""bảng giá niêm yết, mã khuyến mãi và giá gốc của khoản học phí

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-01 03:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'course_prices',
        sa.Column('class_id', sa.Integer(), nullable=False),
        sa.Column('unit_price', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('sessions', sa.Integer(), nullable=False),
        sa.Column('materials_fee', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['class_id'], ['classes.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('class_id'),
    )
    op.create_table(
        'promo_codes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=32), nullable=False),
        sa.Column('percent', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=200), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_promo_codes_code'), 'promo_codes', ['code'], unique=True)
    # Các khoản cũ không có giá gốc nên ba cột đều cho phép NULL
    op.add_column('tuition_records', sa.Column('base_amount', sa.Numeric(precision=12, scale=2), nullable=True))
    op.add_column('tuition_records', sa.Column('discount_percent', sa.Integer(), nullable=True))
    op.add_column('tuition_records', sa.Column('promo_code', sa.String(length=32), nullable=True))


def downgrade() -> None:
    op.drop_column('tuition_records', 'promo_code')
    op.drop_column('tuition_records', 'discount_percent')
    op.drop_column('tuition_records', 'base_amount')
    op.drop_index(op.f('ix_promo_codes_code'), table_name='promo_codes')
    op.drop_table('promo_codes')
    op.drop_table('course_prices')
