"""scan place names — a scan remembers the city its location was guessed to be

A scan's coordinates are Cloudflare's city-level estimate from the visitor's
address, which the Scan page already knows by name: it shows "near DeLand,
Florida" beside the box that sends them. Only the numbers were sent, so the
operator's pile showed 29.042, -81.286 and left the city to be looked up.
`place_name` is that same name, sent with the coordinates it describes and
carried onto the contribution when the file is kept.

It is the page's word, from a stranger's browser, and is shown as that. Rows
from before this have NULL: the name was never sent, and nothing here looks
one up.

Revision ID: 0047_scan_place_names
Revises: 0046_demo_presses
"""

import sqlalchemy as sa
from alembic import op

revision = "0047_scan_place_names"
down_revision = "0046_demo_presses"
branch_labels = None
depends_on = None

TABLES = ("demo_scans", "scan_contributions")


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for table in TABLES:
        if "place_name" not in {column["name"] for column in inspector.get_columns(table)}:
            op.add_column(table, sa.Column("place_name", sa.Text()))


def downgrade() -> None:
    for table in TABLES:
        with op.batch_alter_table(table) as batch:
            batch.drop_column("place_name")
