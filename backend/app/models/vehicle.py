from typing import List, TYPE_CHECKING
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

if TYPE_CHECKING:
    from app.models.signal import Signal
    from app.models.fault_code import FaultCode
    from app.models.upload import Upload
    from app.models.report import Report
    from app.models.rca_result import RCAResult


class Vehicle(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a physical vehicle in the system.
    Identified uniquely by its VIN (Vehicle Identification Number).
    """
    __tablename__ = "vehicles"

    vin: Mapped[str] = mapped_column(
        String(17),
        unique=True,
        nullable=False,
        index=True
    )
    make: Mapped[str] = mapped_column(String(50), nullable=False)
    model: Mapped[str] = mapped_column(String(50), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)

    # Relationships
    signals: Mapped[List["Signal"]] = relationship(
        "Signal",
        back_populates="vehicle",
        cascade="all, delete-orphan"
    )
    fault_codes: Mapped[List["FaultCode"]] = relationship(
        "FaultCode",
        back_populates="vehicle",
        cascade="all, delete-orphan"
    )
    uploads: Mapped[List["Upload"]] = relationship(
        "Upload",
        back_populates="vehicle",
        cascade="save-update, merge"
    )
    reports: Mapped[List["Report"]] = relationship(
        "Report",
        back_populates="vehicle",
        cascade="all, delete-orphan"
    )
    rca_results: Mapped[List["RCAResult"]] = relationship(
        "RCAResult",
        back_populates="vehicle",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Vehicle id={self.id} vin={self.vin} make={self.make} model={self.model} year={self.year}>"
