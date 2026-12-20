"""Keep each regional caw on the requested region's shelf.

Existing requests have no region. A NULL region still means the original
recipe, including for every CrowGPT2 clip already waiting to be served.
"""

import sqlalchemy as sa
from alembic import op

revision = "0048_generation_region"
down_revision = "0047_scan_place_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = sa.inspect(op.get_bind()).get_columns("generations")
    if "region" not in {column["name"] for column in columns}:
        op.add_column("generations", sa.Column("region", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("generations") as batch:
        batch.drop_column("region")
