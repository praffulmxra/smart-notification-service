from datetime import datetime,timezone
from sqlalchemy import Column, DateTime, Integer, String, Text
from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Text, primary_key=True, index=True)
    recipient = Column(Text, nullable=False)
    message = Column(Text, nullable=False)
    type = Column(Text, nullable=False)
    idempotency_key = Column(Text, unique=True, index=True, nullable=False)
    request_hash = Column(String(64), nullable=False)
    status = Column(Text, default="queued", nullable=False)
    channel = Column(Text, nullable=True)
    attempts = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))