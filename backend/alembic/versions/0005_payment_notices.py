"""thông báo tiền về để đối soát học phí

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-01 03:30:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'payment_notices',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('content', sa.String(length=200), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('result', sa.String(length=32), nullable=True),
        sa.Column('tuition_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['tuition_id'], ['tuition_records.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_payment_notices_received_at'), 'payment_notices', ['received_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_payment_notices_received_at'), table_name='payment_notices')
    op.drop_table('payment_notices')
