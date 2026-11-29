"""add parent_scan_id for rescan lineage

Revision ID: 0002_parent_scan
Revises: 0001_initial
Create Date: 2026-11-29

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_parent_scan"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("scans", sa.Column("parent_scan_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_scans_parent_scan_id"), "scans", ["parent_scan_id"], unique=False)
    op.create_foreign_key(
        "fk_scans_parent_scan_id",
        "scans",
        "scans",
        ["parent_scan_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_scans_parent_scan_id", "scans", type_="foreignkey")
    op.drop_index(op.f("ix_scans_parent_scan_id"), table_name="scans")
    op.drop_column("scans", "parent_scan_id")