"""
SQLAlchemy ORM models for the Visitor Management System.

Two-table design:
  - Visitors: Stores visitor identity (one record per unique person).
  - VisitLogs: Stores each visit event with entry/exit timestamps.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from database import Base


class Visitor(Base):
    """
    Stores visitor identity information.
    A visitor can have multiple visit logs (one per visit).
    """
    __tablename__ = "visitors"

    visitor_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(150), nullable=False)
    phone_number = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(255), nullable=True)
    photo_url = Column(Text, nullable=True)  # Base64 or file path for visitor photo
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationship: one visitor -> many visit logs
    visit_logs = relationship("VisitLog", back_populates="visitor", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Visitor(id={self.visitor_id}, name='{self.full_name}', phone='{self.phone_number}')>"


class VisitLog(Base):
    """
    Stores individual visit records with entry/exit timestamps.
    Each log is linked to a visitor via foreign key.
    """
    __tablename__ = "visit_logs"

    log_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    visitor_id = Column(Integer, ForeignKey("visitors.visitor_id"), nullable=False)
    host_name = Column(String(150), nullable=False)
    purpose = Column(String(255), nullable=False)
    entry_time = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    exit_time = Column(DateTime, nullable=True)  # Null until checkout
    status = Column(String(20), default="ACTIVE")  # ACTIVE or COMPLETED
    badge_number = Column(String(50), nullable=True)
    qr_code = Column(Text, nullable=True)  # QR code data for quick checkout

    # Relationship: many visit logs -> one visitor
    visitor = relationship("Visitor", back_populates="visit_logs")

    @property
    def duration_minutes(self):
        """Calculate visit duration in minutes. Returns None if still active."""
        if self.exit_time and self.entry_time:
            delta = self.exit_time - self.entry_time
            return round(delta.total_seconds() / 60, 1)
        return None

    def __repr__(self):
        return f"<VisitLog(id={self.log_id}, visitor={self.visitor_id}, status='{self.status}')>"
