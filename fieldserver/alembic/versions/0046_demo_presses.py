"""demo presses — how the promo's CrowGPT buttons are used

The promo's "Ask it yourself" buttons answer from `generations`, and a served
row is pruned a day later (stores/demo.py), so nothing on this server could
say how often anybody pressed one, which items they asked for, or how many
were turned away. `demo_presses` is one row per press, kept.

It does not keep the address. The chat tells its visitor nothing about
addresses, unlike the Scan page (0043), so a press carries a `visitor` mark
instead: the address keyed with a random salt that exists for one UTC day
(`demo_press_salts`) and is deleted when the day ends. Inside a day the mark
tells one visitor's ten presses from ten visitors'; afterwards it cannot be
turned back into an address or matched to another day's.

`generation_id` is the clip that answered, with no foreign key: that row is
gone within a day and the press outlives it.

Revision ID: 0046_demo_presses
Revises: 0045_analysis_co_detections
"""

import sqlalchemy as sa
from alembic import op

revision = "0046_demo_presses"
down_revision = "0045_analysis_co_detections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "demo_presses" not in tables:
        op.create_table(
            "demo_presses",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("created_at", sa.Text(), nullable=False),
            # The UTC date of created_at, stored so a range is an index scan.
            sa.Column("day", sa.Text(), nullable=False),
            sa.Column("item", sa.Text(), nullable=False),
            sa.Column("outcome", sa.Text(), nullable=False),
            sa.Column("visitor", sa.Text()),
            sa.Column("generation_id", sa.Integer()),
        )
        op.create_index("ix_demo_presses_day", "demo_presses", ["day"])
    if "demo_press_salts" not in tables:
        op.create_table(
            "demo_press_salts",
            sa.Column("day", sa.Text(), primary_key=True),
            sa.Column("salt", sa.Text(), nullable=False),
        )


def downgrade() -> None:
    op.drop_table("demo_press_salts")
    op.drop_index("ix_demo_presses_day", table_name="demo_presses")
    op.drop_table("demo_presses")
