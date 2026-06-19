from uuid import UUID
from typing import TYPE_CHECKING, Optional, Any
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents an AI-generated or system-generated diagnostic health report for a vehicle.
    """
    __tablename__ = "reports"

    vehicle_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[Any] = mapped_column(JSONB, nullable=False)  # Contains JSON-structured metrics and analysis

    # Relationships
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="reports")

    def __repr__(self) -> str:
        return f"<Report id={self.id} vehicle_id={self.vehicle_id} title={self.title} created_at={self.created_at}>"
