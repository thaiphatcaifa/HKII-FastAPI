"""email của người dùng và hộp thư đi cho email nhắc việc giáo viên

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01 04:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('email', sa.String(length=254), nullable=True))
    op.create_table(
        'email_outbox',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('class_id', sa.Integer(), nullable=False),
        sa.Column('teacher_id', sa.Integer(), nullable=True),
        sa.Column('to_email', sa.String(length=254), nullable=True),
        sa.Column('session_date', sa.Date(), nullable=False),
        sa.Column('subject', sa.String(length=200), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('error', sa.String(length=300), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['class_id'], ['classes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['teacher_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('class_id', 'session_date', name='uq_digest_class_day'),
    )
    op.create_index(op.f('ix_email_outbox_class_id'), 'email_outbox', ['class_id'], unique=False)
    op.create_index(op.f('ix_email_outbox_created_at'), 'email_outbox', ['created_at'], unique=False)
    op.create_index(op.f('ix_email_outbox_teacher_id'), 'email_outbox', ['teacher_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_email_outbox_teacher_id'), table_name='email_outbox')
    op.drop_index(op.f('ix_email_outbox_created_at'), table_name='email_outbox')
    op.drop_index(op.f('ix_email_outbox_class_id'), table_name='email_outbox')
    op.drop_table('email_outbox')
    op.drop_column('users', 'email')
