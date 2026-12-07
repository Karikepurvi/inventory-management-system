
from sqlalchemy import (
    Column, Integer, String, Boolean,
    DateTime, ForeignKey
)
from sqlalchemy.sql import func

from app.database.connection import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    title = Column(String(150), nullable=False)
    message = Column(String(500), nullable=False)

    notification_type = Column(
        String(50),
        nullable=False
    )

    entity_type = Column(String(50), nullable=True)
    entity_id = Column(Integer, nullable=True)

    is_read = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
