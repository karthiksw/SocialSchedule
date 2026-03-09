"""
Script to run database migrations.
"""

from flask_migrate import Migrate, init, migrate, upgrade
from app import app
from database_new import db
import os
import shutil
import configparser

ENV_CONTENT = """from __future__ import with_statement

import logging
from logging.config import fileConfig

from flask import current_app

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
fileConfig(config.config_file_name)
logger = logging.getLogger('alembic.env')

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
config.set_main_option(
    'sqlalchemy.url',
    str(current_app.extensions['migrate'].db.get_engine().url).replace('%', '%%'))
target_metadata = current_app.extensions['migrate'].db.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline():
    \"\"\"Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    \"\"\"
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    \"\"\"Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    \"\"\"

    # this callback is used to prevent an auto-migration from being generated
    # when there are no changes to the schema
    # reference: http://alembic.zzzcomputing.com/en/latest/cookbook.html
    def process_revision_directives(context, revision, directives):
        if getattr(config.cmd_opts, 'autogenerate', False):
            script = directives[0]
            if script.upgrade_ops.is_empty():
                directives[:] = []
                logger.info('No changes in schema detected.')

    connectable = current_app.extensions['migrate'].db.get_engine()

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            process_revision_directives=process_revision_directives,
            **current_app.extensions['migrate'].configure_args
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()"""

MIGRATION_CONTENT = """\"\"\"Add team_id and repository fields to GitHubPullRequest

Revision ID: add_team_id_to_github_pr
Revises: 
Create Date: 2024-03-21 10:00:00.000000

\"\"\"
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
    op.execute(\"\"\"
        UPDATE github_pull_requests gpr
        SET team_id = r.team_id,
            repository = r.name
        FROM repositories r
        WHERE gpr.repo_id = r.id
    \"\"\")
    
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
    op.drop_column('github_pull_requests', 'repository')"""

# Initialize Flask-Migrate
migrate = Migrate(app, db)

def run_migrations():
    """Run all pending migrations."""
    try:
        with app.app_context():
            # Initialize migrations if not already initialized
            init()
            
            # Create migration
            migrate()
            
            # Apply migration
            upgrade()
            
            print("✅ Migrations completed successfully")
        
    except Exception as e:
        print(f"❌ Error running migrations: {str(e)}")
        raise

if __name__ == "__main__":
    run_migrations() 