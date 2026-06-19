from uuid import UUID
from typing import TYPE_CHECKING, Optional
from sqlalchemy import ForeignKey, String, BigInteger, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class Upload(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents an uploaded data file (e.g., telemetry log, DBC configuration file)
    processed by the platform.
    """
    __tablename__ = "uploads"

    vehicle_id: Mapped[Optional[UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")  # 'pending', 'processing', 'completed', 'failed'
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle", back_populates="uploads")

    def __repr__(self) -> str:
        return f"<Upload id={self.id} vehicle_id={self.vehicle_id} filename={self.filename} status={self.status}>"
