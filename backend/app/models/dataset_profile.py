
import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class DatasetProfile(TimestampMixin, Base):
    __tablename__ = "dataset_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    total_rows: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    total_columns: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    duplicate_rows: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    column_profiles: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )

    quality_issues: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    profiled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
