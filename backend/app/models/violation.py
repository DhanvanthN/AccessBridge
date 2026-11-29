import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.scan import Scan


class Violation(Base):
    __tablename__ = "violations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    scan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scans.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rule_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    impact: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    help: Mapped[str] = mapped_column(Text, nullable=False)
    help_url: Mapped[str] = mapped_column(String(512), nullable=False)
    wcag_tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    affected_node_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    scan: Mapped["Scan"] = relationship("Scan", back_populates="violations")
    nodes: Mapped[List["ViolationNode"]] = relationship(
        "ViolationNode",
        back_populates="violation",
        cascade="all, delete-orphan",
    )


class ViolationNode(Base):
    __tablename__ = "violation_nodes"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    violation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("violations.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    html: Mapped[str] = mapped_column(Text, nullable=False)
    target_selector: Mapped[str] = mapped_column(String(2048), nullable=False)
    failure_summary: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_guidance: Mapped[str] = mapped_column(Text, nullable=False)

    violation: Mapped["Violation"] = relationship("Violation", back_populates="nodes")