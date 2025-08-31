"""Add indexes for timeline performance

Revision ID: timeline_indexes
Revises: 0527e401f32d
Create Date: 2024-08-31

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'timeline_indexes'
down_revision = '0527e401f32d'
branch_labels = None
depends_on = None


def upgrade():
    """Add indexes for timeline performance."""
    # Create indexes on frequently queried columns
    op.create_index('ix_events_time_start', 'events', ['time_start'])
    op.create_index('ix_events_source_type', 'events', ['source_type'])
    op.create_index('ix_events_confidence', 'events', ['confidence'])
    
    # Composite index for common filter combinations
    op.create_index('ix_events_source_time_confidence', 'events', 
                   ['source_type', 'time_start', 'confidence'])


def downgrade():
    """Remove timeline indexes."""
    op.drop_index('ix_events_source_time_confidence', table_name='events')
    op.drop_index('ix_events_confidence', table_name='events')
    op.drop_index('ix_events_source_type', table_name='events')
    op.drop_index('ix_events_time_start', table_name='events')