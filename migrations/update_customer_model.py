from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'update_customer_model'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns to the customer table
    op.add_column('customer', sa.Column('custom_fields', postgresql.JSON(astext_type=sa.Text()), nullable=True))
    op.add_column('customer', sa.Column('tags', postgresql.JSON(astext_type=sa.Text()), nullable=True))
    op.add_column('customer', sa.Column('preferences', postgresql.JSON(astext_type=sa.Text()), nullable=True))
    op.add_column('customer', sa.Column('language_preference', sa.String(10), nullable=True, server_default='he'))
    op.add_column('customer', sa.Column('referral_source', sa.String(100), nullable=True))
    op.add_column('customer', sa.Column('birthday', sa.Date(), nullable=True))
    
    # For existing columns that might be missing
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    columns = [column['name'] for column in inspector.get_columns('customer')]
    
    if 'status' not in columns:
        op.add_column('customer', sa.Column('status', sa.String(20), nullable=True, server_default='active'))
    
    if 'last_contact' not in columns:
        op.add_column('customer', sa.Column('last_contact', sa.DateTime(), nullable=True))


def downgrade():
    # Remove the newly added columns
    op.drop_column('customer', 'custom_fields')
    op.drop_column('customer', 'tags')
    op.drop_column('customer', 'preferences')
    op.drop_column('customer', 'language_preference')
    op.drop_column('customer', 'referral_source')
    op.drop_column('customer', 'birthday')
    op.drop_column('customer', 'status')
    op.drop_column('customer', 'last_contact')
