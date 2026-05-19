"""
Pydantic schemas for request/response validation in the Visitor Management System.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ─── Visitor Schemas ─────────────────────────────────────────────────

class VisitorCreate(BaseModel):
    """Schema for creating a new visitor profile."""
    full_name: str = Field(..., min_length=2, max_length=150, description="Visitor's full name")
    phone_number: str = Field(..., min_length=7, max_length=20, description="Visitor's phone number")
    email: Optional[str] = Field(None, max_length=255, description="Visitor's email (optional)")
    photo_url: Optional[str] = Field(None, description="Base64 photo data (optional)")


class VisitorResponse(BaseModel):
    """Schema for returning visitor data."""
    visitor_id: int
    full_name: str
    phone_number: str
    email: Optional[str] = None
    photo_url: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─── Check-In Schemas ────────────────────────────────────────────────

class CheckInRequest(BaseModel):
    """Schema for the check-in process. Creates visitor + visit log in one step."""
    full_name: str = Field(..., min_length=2, max_length=150)
    phone_number: str = Field(..., min_length=7, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    photo_url: Optional[str] = None
    host_name: str = Field(..., min_length=2, max_length=150, description="Name of the person being visited")
    purpose: str = Field(..., min_length=2, max_length=255, description="Purpose of the visit")


class CheckInResponse(BaseModel):
    """Response after successful check-in."""
    message: str
    log_id: int
    visitor_id: int
    visitor_name: str
    host_name: str
    entry_time: datetime
    badge_number: Optional[str] = None
    qr_code: Optional[str] = None

    class Config:
        from_attributes = True


# ─── Check-Out Schemas ───────────────────────────────────────────────

class CheckOutResponse(BaseModel):
    """Response after successful check-out."""
    message: str
    log_id: int
    visitor_name: str
    entry_time: datetime
    exit_time: datetime
    duration_minutes: float
    status: str

    class Config:
        from_attributes = True


# ─── Visit Log Schemas ───────────────────────────────────────────────

class VisitLogResponse(BaseModel):
    """Schema for returning visit log data with visitor details."""
    log_id: int
    visitor_id: int
    visitor_name: str
    visitor_phone: str
    host_name: str
    purpose: str
    entry_time: datetime
    exit_time: Optional[datetime] = None
    status: str
    duration_minutes: Optional[float] = None
    badge_number: Optional[str] = None

    class Config:
        from_attributes = True


# ─── Dashboard Stats Schema ─────────────────────────────────────────

class DashboardStats(BaseModel):
    """Schema for dashboard statistics."""
    total_visitors_today: int
    currently_active: int
    checked_out_today: int
    total_all_time: int
    avg_duration_minutes: Optional[float] = None
