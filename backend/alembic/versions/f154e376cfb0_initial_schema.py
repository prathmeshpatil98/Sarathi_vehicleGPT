"""initial_schema

Revision ID: f154e376cfb0
Revises: 
Create Date: 2026-06-18 21:15:28.393745

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'f154e376cfb0'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. vehicles table
    op.create_table(
        'vehicles',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vin', sa.String(length=17), nullable=False),
        sa.Column('make', sa.String(length=50), nullable=False),
        sa.Column('model', sa.String(length=50), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_vehicles_id'), 'vehicles', ['id'], unique=False)
    op.create_index(op.f('ix_vehicles_vin'), 'vehicles', ['vin'], unique=True)

    # 2. signal_metadata table
    op.create_table(
        'signal_metadata',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('unit', sa.String(length=30), nullable=True),
        sa.Column('data_type', sa.String(length=30), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_signal_metadata_id'), 'signal_metadata', ['id'], unique=False)
    op.create_index(op.f('ix_signal_metadata_name'), 'signal_metadata', ['name'], unique=True)

    # 3. signals table
    op.create_table(
        'signals',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vehicle_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('value', sa.Double(), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_signals_id'), 'signals', ['id'], unique=False)
    op.create_index(op.f('ix_signals_vehicle_id'), 'signals', ['vehicle_id'], unique=False)
    op.create_index(op.f('ix_signals_name'), 'signals', ['name'], unique=False)
    op.create_index(op.f('ix_signals_timestamp'), 'signals', ['timestamp'], unique=False)
    
    # Composite indexes for time-series optimization
    op.create_index('ix_signals_vehicle_id_timestamp', 'signals', ['vehicle_id', sa.text('timestamp DESC')], unique=False)
    op.create_index('ix_signals_name_timestamp', 'signals', ['name', sa.text('timestamp DESC')], unique=False)

    # 4. fault_codes table
    op.create_table(
        'fault_codes',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vehicle_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('code', sa.String(length=10), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fault_codes_id'), 'fault_codes', ['id'], unique=False)
    op.create_index(op.f('ix_fault_codes_vehicle_id'), 'fault_codes', ['vehicle_id'], unique=False)
    op.create_index(op.f('ix_fault_codes_code'), 'fault_codes', ['code'], unique=False)
    op.create_index(op.f('ix_fault_codes_timestamp'), 'fault_codes', ['timestamp'], unique=False)
    
    # Composite index for chronological vehicle faults
    op.create_index('ix_fault_codes_vehicle_id_timestamp', 'fault_codes', ['vehicle_id', sa.text('timestamp DESC')], unique=False)

    # 5. uploads table
    op.create_table(
        'uploads',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vehicle_id', sa.UUID(as_uuid=True), nullable=True),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=1024), nullable=False),
        sa.Column('file_size', sa.BigInteger(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_uploads_id'), 'uploads', ['id'], unique=False)
    op.create_index(op.f('ix_uploads_vehicle_id'), 'uploads', ['vehicle_id'], unique=False)

    # 6. reports table
    op.create_table(
        'reports',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vehicle_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('content', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_reports_id'), 'reports', ['id'], unique=False)
    op.create_index(op.f('ix_reports_vehicle_id'), 'reports', ['vehicle_id'], unique=False)

    # 7. rca_results table
    op.create_table(
        'rca_results',
        sa.Column('id', sa.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('vehicle_id', sa.UUID(as_uuid=True), nullable=False),
        sa.Column('fault_code_id', sa.UUID(as_uuid=True), nullable=True),
        sa.Column('root_cause', sa.Text(), nullable=False),
        sa.Column('confidence_score', sa.Double(), nullable=False),
        sa.Column('recommendations', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['fault_code_id'], ['fault_codes.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_rca_results_id'), 'rca_results', ['id'], unique=False)
    op.create_index(op.f('ix_rca_results_vehicle_id'), 'rca_results', ['vehicle_id'], unique=False)
    op.create_index(op.f('ix_rca_results_fault_code_id'), 'rca_results', ['fault_code_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('rca_results')
    op.drop_table('reports')
    op.drop_table('uploads')
    op.drop_table('fault_codes')
    op.drop_table('signals')
    op.drop_table('signal_metadata')
    op.drop_table('vehicles')
