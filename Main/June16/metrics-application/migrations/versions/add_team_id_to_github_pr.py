"""Add team_id and repository fields to GitHubPullRequest

Revision ID: add_team_id_to_github_pr
Revises: 
Create Date: 2024-03-21 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_team_id_to_github_pr'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Add team_id column with foreign key constraint
    op.add_column('github_pull_requests', sa.Column('team_id', sa.Integer(), nullable=True))
    op.add_column('github_pull_requests', sa.Column('repository', sa.String(length=255), nullable=True))
    
    # Create foreign key constraint
    op.create_foreign_key(
        'fk_github_pr_team_id', 
        'github_pull_requests', 'teams',
        ['team_id'], ['id'],
        ondelete='CASCADE'
    )
    
    # Create index on team_id
    op.create_index('ix_github_pr_team', 'github_pull_requests', ['team_id'])
    
    # Update existing records to set team_id based on repository relationship
    op.execute("""
        UPDATE github_pull_requests gpr
        SET team_id = r.team_id,
            repository = r.name
        FROM repositories r
        WHERE gpr.repo_id = r.id
    """)
    
    # Make team_id not nullable after data migration
    op.alter_column('github_pull_requests', 'team_id',
                    existing_type=sa.Integer(),
                    nullable=False)
    op.alter_column('github_pull_requests', 'repository',
                    existing_type=sa.String(length=255),
                    nullable=False)


def downgrade():
    # Remove foreign key constraint
    op.drop_constraint('fk_github_pr_team_id', 'github_pull_requests', type_='foreignkey')
    
    # Remove index
    op.drop_index('ix_github_pr_team', table_name='github_pull_requests')
    
    # Remove columns
    op.drop_column('github_pull_requests', 'team_id')
    op.drop_column('github_pull_requests', 'repository')