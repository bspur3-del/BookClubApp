"""allow quarter-point member ratings (integer -> float)

Revision ID: 006
Revises: 005
Create Date: 2026-12-22
"""
from alembic import op
import sqlalchemy as sa

revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('ratings') as batch:
        batch.alter_column('rating', existing_type=sa.Integer(), type_=sa.Float(), existing_nullable=False)
    with op.batch_alter_table('past_book_ratings') as batch:
        batch.alter_column('rating', existing_type=sa.Integer(), type_=sa.Float(), existing_nullable=False)


def downgrade():
    with op.batch_alter_table('ratings') as batch:
        batch.alter_column('rating', existing_type=sa.Float(), type_=sa.Integer(), existing_nullable=False)
    with op.batch_alter_table('past_book_ratings') as batch:
        batch.alter_column('rating', existing_type=sa.Float(), type_=sa.Integer(), existing_nullable=False)