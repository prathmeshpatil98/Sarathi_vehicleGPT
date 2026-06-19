from typing import Optional
from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class SignalMetadata(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Metadata for telemetry signals (e.g., speed, fuel level, coolant temperature).
    Defines telemetry properties, units of measurement, and target types.
    """
    __tablename__ = "signal_metadata"

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )
    unit: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    data_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<SignalMetadata id={self.id} name={self.name} unit={self.unit} data_type={self.data_type}>"
