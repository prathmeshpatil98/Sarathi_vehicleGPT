from datetime import datetime
from uuid import UUID
from typing import TYPE_CHECKING
from sqlalchemy import ForeignKey, String, Double, DateTime, func, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.vehicle import Vehicle


class Signal(Base, UUIDPrimaryKeyMixin):
    """
    Represents an individual telemetry or sensor reading from a vehicle.
    This is time-series data and is treated as immutable.
    """
    __tablename__ = "signals"

    vehicle_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Double, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="signals")

    # Composite indexes for telemetry performance
    __table_args__ = (
        Index("ix_signals_vehicle_id_timestamp", "vehicle_id", timestamp.desc()),
        Index("ix_signals_name_timestamp", "name", timestamp.desc()),
    )

    def __repr__(self) -> str:
        return f"<Signal id={self.id} vehicle_id={self.vehicle_id} name={self.name} value={self.value} timestamp={self.timestamp}>"
