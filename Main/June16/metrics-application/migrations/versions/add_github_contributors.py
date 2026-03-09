"""add github contributors table

Revision ID: add_github_contributors
Revises: None
Create Date: 2024-03-29 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_github_contributors'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Create github_contributors table
    op.create_table('github_contributors',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('team_id', sa.Integer(), nullable=False),
        sa.Column('repo_id', sa.Integer(), nullable=False),
        sa.Column('repository', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=False),
        sa.Column('contributions', sa.Integer(), nullable=False),
        sa.Column('batch_id', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['repo_id'], ['repositories.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['team_id'], ['teams.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('repo_id', 'username', name='uq_github_contributor_repo_user')
    )
    
    # Create indexes
    op.create_index('ix_github_contributor_repo', 'github_contributors', ['repo_id'])
    op.create_index('ix_github_contributor_team', 'github_contributors', ['team_id'])


def downgrade():
    # Drop indexes
    op.drop_index('ix_github_contributor_team', 'github_contributors')
    op.drop_index('ix_github_contributor_repo', 'github_contributors')
    
    # Drop table
    op.drop_table('github_contributors') 