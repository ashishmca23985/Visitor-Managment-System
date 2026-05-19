"""
Visitor Management System — FastAPI Backend
============================================
A complete REST API for tracking visitor entry and exit with timestamps,
QR code generation, photo capture, and real-time dashboard analytics.

Run with:  uvicorn main:app --reload --port 8000
"""

import io
import base64
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

import qrcode
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from database import engine, get_db, Base
from models import Visitor, VisitLog
from schemas import (
    CheckInRequest, CheckInResponse,
    CheckOutResponse,
    VisitLogResponse, DashboardStats,
    VisitorResponse,
)

# ─── Create database tables on startup ───────────────────────────────
Base.metadata.create_all(bind=engine)

# ─── FastAPI Application ─────────────────────────────────────────────
app = FastAPI(
    title="Visitor Management System",
    description="Track visitor entry and exit with timestamps, QR codes, and analytics.",
    version="1.0.0",
)

# Serve the frontend static files
app.mount("/static", StaticFiles(directory="static"), name="static")


# ─── Utility Functions ───────────────────────────────────────────────

def generate_badge_number() -> str:
    """Generate a unique badge number for a visit."""
    return f"VMS-{uuid.uuid4().hex[:8].upper()}"


def generate_qr_code(data: str) -> str:
    """Generate a QR code image as a base64-encoded PNG string."""
    qr = qrcode.QRCode(version=1, box_size=6, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1a1a2e", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def get_ist_now() -> datetime:
    """Get current time in IST (UTC+5:30)."""
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist)


# ─── Root — Serve Frontend ───────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_frontend():
    """Serve the main frontend HTML page."""
    return FileResponse("static/index.html")


# ─── API: Check-In ──────────────────────────────────────────────────

@app.post("/api/checkin", response_model=CheckInResponse, tags=["Check-In/Out"])
def check_in(request: CheckInRequest, db: Session = Depends(get_db)):
    """
    Check in a visitor. Creates visitor profile if first visit,
    reuses existing profile if phone number matches.
    Automatically stamps the entry time.
    """
    # Step 1: Find or create visitor profile
    visitor = db.query(Visitor).filter(
        Visitor.phone_number == request.phone_number
    ).first()

    if visitor:
        # Update name/email if provided (visitor may have changed details)
        visitor.full_name = request.full_name
        if request.email:
            visitor.email = request.email
        if request.photo_url:
            visitor.photo_url = request.photo_url
    else:
        # Create new visitor profile
        visitor = Visitor(
            full_name=request.full_name,
            phone_number=request.phone_number,
            email=request.email,
            photo_url=request.photo_url,
        )
        db.add(visitor)
        db.flush()  # Get the visitor_id before creating log

    # Step 2: Check if visitor already has an active visit
    active_visit = db.query(VisitLog).filter(
        and_(VisitLog.visitor_id == visitor.visitor_id, VisitLog.status == "ACTIVE")
    ).first()

    if active_visit:
        raise HTTPException(
            status_code=400,
            detail=f"Visitor '{visitor.full_name}' already has an active visit (Log #{active_visit.log_id}). Please check out first.",
        )

    # Step 3: Create the visit log with automatic entry timestamp
    badge = generate_badge_number()
    now = get_ist_now()

    visit_log = VisitLog(
        visitor_id=visitor.visitor_id,
        host_name=request.host_name,
        purpose=request.purpose,
        entry_time=now,
        status="ACTIVE",
        badge_number=badge,
    )
    db.add(visit_log)
    db.flush()

    # Step 4: Generate QR code containing the log ID for quick checkout
    qr_data = f"VMS-CHECKOUT:{visit_log.log_id}:{badge}"
    visit_log.qr_code = generate_qr_code(qr_data)

    db.commit()
    db.refresh(visit_log)

    return CheckInResponse(
        message=f"Welcome, {visitor.full_name}! You have been checked in successfully.",
        log_id=visit_log.log_id,
        visitor_id=visitor.visitor_id,
        visitor_name=visitor.full_name,
        host_name=visit_log.host_name,
        entry_time=visit_log.entry_time,
        badge_number=badge,
        qr_code=visit_log.qr_code,
    )


# ─── API: Check-Out ─────────────────────────────────────────────────

@app.put("/api/checkout/{log_id}", response_model=CheckOutResponse, tags=["Check-In/Out"])
def check_out(log_id: int, db: Session = Depends(get_db)):
    """
    Check out a visitor by log ID.
    Stamps the exit time and calculates visit duration.
    """
    visit_log = db.query(VisitLog).filter(VisitLog.log_id == log_id).first()

    if not visit_log:
        raise HTTPException(status_code=404, detail=f"Visit log #{log_id} not found.")

    if visit_log.status == "COMPLETED":
        raise HTTPException(
            status_code=400,
            detail=f"Visit log #{log_id} is already checked out.",
        )

    # Stamp exit time and update status
    now = get_ist_now()
    visit_log.exit_time = now
    visit_log.status = "COMPLETED"

    db.commit()
    db.refresh(visit_log)

    # Get visitor name
    visitor = db.query(Visitor).filter(Visitor.visitor_id == visit_log.visitor_id).first()

    return CheckOutResponse(
        message=f"Goodbye, {visitor.full_name}! Visit completed.",
        log_id=visit_log.log_id,
        visitor_name=visitor.full_name,
        entry_time=visit_log.entry_time,
        exit_time=visit_log.exit_time,
        duration_minutes=visit_log.duration_minutes or 0.0,
        status=visit_log.status,
    )


# ─── API: Active Visits ─────────────────────────────────────────────

@app.get("/api/active-visits", response_model=list[VisitLogResponse], tags=["Visits"])
def get_active_visits(db: Session = Depends(get_db)):
    """Get all visitors currently checked in (status = ACTIVE)."""
    logs = (
        db.query(VisitLog)
        .join(Visitor)
        .filter(VisitLog.status == "ACTIVE")
        .order_by(VisitLog.entry_time.desc())
        .all()
    )

    return [
        VisitLogResponse(
            log_id=log.log_id,
            visitor_id=log.visitor_id,
            visitor_name=log.visitor.full_name,
            visitor_phone=log.visitor.phone_number,
            host_name=log.host_name,
            purpose=log.purpose,
            entry_time=log.entry_time,
            exit_time=log.exit_time,
            status=log.status,
            duration_minutes=log.duration_minutes,
            badge_number=log.badge_number,
        )
        for log in logs
    ]


# ─── API: All Visit Logs ────────────────────────────────────────────

@app.get("/api/visits", response_model=list[VisitLogResponse], tags=["Visits"])
def get_all_visits(
    status: Optional[str] = Query(None, description="Filter by status: ACTIVE or COMPLETED"),
    date: Optional[str] = Query(None, description="Filter by date: YYYY-MM-DD"),
    search: Optional[str] = Query(None, description="Search by visitor name or phone"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get all visit logs with optional filters for status, date, and search."""
    query = db.query(VisitLog).join(Visitor)

    if status:
        query = query.filter(VisitLog.status == status.upper())

    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            # Filter by date portion of entry_time
            query = query.filter(func.date(VisitLog.entry_time) == target_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (Visitor.full_name.ilike(search_term)) | (Visitor.phone_number.ilike(search_term))
        )

    logs = query.order_by(VisitLog.entry_time.desc()).limit(limit).all()

    return [
        VisitLogResponse(
            log_id=log.log_id,
            visitor_id=log.visitor_id,
            visitor_name=log.visitor.full_name,
            visitor_phone=log.visitor.phone_number,
            host_name=log.host_name,
            purpose=log.purpose,
            entry_time=log.entry_time,
            exit_time=log.exit_time,
            status=log.status,
            duration_minutes=log.duration_minutes,
            badge_number=log.badge_number,
        )
        for log in logs
    ]


# ─── API: Dashboard Stats ───────────────────────────────────────────

@app.get("/api/dashboard/stats", response_model=DashboardStats, tags=["Dashboard"])
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get aggregated statistics for the admin dashboard."""
    now = get_ist_now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Total visitors today (checked in today)
    total_today = db.query(VisitLog).filter(VisitLog.entry_time >= today_start).count()

    # Currently active visitors
    currently_active = db.query(VisitLog).filter(VisitLog.status == "ACTIVE").count()

    # Checked out today
    checked_out_today = db.query(VisitLog).filter(
        and_(VisitLog.exit_time >= today_start, VisitLog.status == "COMPLETED")
    ).count()

    # Total all time
    total_all_time = db.query(VisitLog).count()

    # Average visit duration (completed visits only)
    completed_logs = (
        db.query(VisitLog)
        .filter(and_(VisitLog.status == "COMPLETED", VisitLog.exit_time.isnot(None)))
        .all()
    )
    if completed_logs:
        durations = [log.duration_minutes for log in completed_logs if log.duration_minutes]
        avg_duration = round(sum(durations) / len(durations), 1) if durations else None
    else:
        avg_duration = None

    return DashboardStats(
        total_visitors_today=total_today,
        currently_active=currently_active,
        checked_out_today=checked_out_today,
        total_all_time=total_all_time,
        avg_duration_minutes=avg_duration,
    )


# ─── API: Search Visitor by Phone ───────────────────────────────────

@app.get("/api/visitors/search", response_model=Optional[VisitorResponse], tags=["Visitors"])
def search_visitor(phone: str = Query(..., description="Phone number to search"), db: Session = Depends(get_db)):
    """Search for a visitor by phone number."""
    visitor = db.query(Visitor).filter(Visitor.phone_number == phone).first()
    if not visitor:
        raise HTTPException(status_code=404, detail="Visitor not found with this phone number.")
    return visitor


# ─── API: Delete Visit Log ──────────────────────────────────────────

@app.delete("/api/visits/{log_id}", tags=["Visits"])
def delete_visit(log_id: int, db: Session = Depends(get_db)):
    """Delete a specific visit log."""
    visit_log = db.query(VisitLog).filter(VisitLog.log_id == log_id).first()
    if not visit_log:
        raise HTTPException(status_code=404, detail=f"Visit log #{log_id} not found.")
    db.delete(visit_log)
    db.commit()
    return {"message": f"Visit log #{log_id} deleted successfully."}


# ─── Health Check ────────────────────────────────────────────────────

@app.get("/api/health", tags=["System"])
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": get_ist_now().isoformat(), "version": "1.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
