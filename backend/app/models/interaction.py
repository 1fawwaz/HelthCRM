"""
Interaction model — represents a single logged HCP visit/call/event.
"""
import datetime as dt
import enum
import uuid

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class InteractionType(str, enum.Enum):
    IN_PERSON = "in_person"
    VIRTUAL = "virtual"
    PHONE_CALL = "phone_call"
    CONFERENCE = "conference"
    EMAIL = "email"


class Sentiment(str, enum.Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    hcp_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hcps.id", ondelete="CASCADE"), nullable=False
    )

    interaction_type: Mapped[InteractionType] = mapped_column(
        Enum(
            InteractionType,
            name="interaction_type_enum",
            values_callable=lambda e: [member.value for member in e],
        ),
        default=InteractionType.IN_PERSON,
        nullable=False,
    )
    meeting_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    products: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    samples_shared: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    brochures_shared: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    competitor_mentioned: Mapped[str | None] = mapped_column(String(255), nullable=True)

    sentiment: Mapped[Sentiment | None] = mapped_column(
        Enum(
            Sentiment,
            name="sentiment_enum",
            values_callable=lambda e: [member.value for member in e],
        ),
        nullable=True,
    )

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    followup_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)

    # Bonus: AI confidence score (0-1) for extracted data
    ai_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="manual")  # manual | ai_chat

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    hcp = relationship("HCP", back_populates="interactions")
    followups = relationship(
        "FollowUp", back_populates="interaction", cascade="all, delete-orphan"
    )
    audit_logs = relationship(
        "AuditLog", back_populates="interaction", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Interaction {self.id} hcp={self.hcp_id} date={self.meeting_date}>"
