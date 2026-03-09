"""Add source and metric_name columns to metrics table

Revision ID: 20240319_add_source_and_metric_name
Revises: 20250613_094215_f74c9a0a7617
Create Date: 2024-03-19 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20240319_add_source_and_metric_name'
down_revision = '20250613_094215_f74c9a0a7617'
branch_labels = None
depends_on = None

def upgrade():
    # Add source column
    op.add_column('metrics', sa.Column('source', sa.String(50), nullable=True))
    
    # Add metric_name column
    op.add_column('metrics', sa.Column('metric_name', sa.String(100), nullable=True))
    
    # Update existing rows with default values
    op.execute("UPDATE metrics SET source = 'github' WHERE source IS NULL")
    op.execute("UPDATE metrics SET metric_name = metric_type WHERE metric_name IS NULL")
    
    # Make columns non-nullable after setting default values
    op.alter_column('metrics', 'source',
                    existing_type=sa.String(50),
                    nullable=False)
    op.alter_column('metrics', 'metric_name',
                    existing_type=sa.String(100),
                    nullable=False)

def downgrade():
    # Remove the columns
    op.drop_column('metrics', 'metric_name')
    op.drop_column('metrics', 'source') 