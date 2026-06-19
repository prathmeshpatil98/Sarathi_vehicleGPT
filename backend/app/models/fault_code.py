from datetime import datetime
from uuid import UUID
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import ForeignKey, String, Text, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle
    from app.models.rca_result import RCAResult


class FaultCode(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents an OBD-II Diagnostic Trouble Code (DTC) logged by a vehicle.
    """
    __tablename__ = "fault_codes"

    vehicle_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="active")  # 'active', 'historic', etc.
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    # Relationships
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="fault_codes")
    rca_results: Mapped[List["RCAResult"]] = relationship(
        "RCAResult",
        back_populates="fault_code",
        cascade="save-update, merge"
    )

    # Composite index for querying faults chronologically for a vehicle
    __table_args__ = (
        Index("ix_fault_codes_vehicle_id_timestamp", "vehicle_id", timestamp.desc()),
    )

    def __repr__(self) -> str:
        return f"<FaultCode id={self.id} vehicle_id={self.vehicle_id} code={self.code} status={self.status} timestamp={self.timestamp}>"
