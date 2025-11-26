"""
API endpoints cho quản lý reminders
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models import Reminder, User
from app.services.reminder_service import ReminderService
from app.api.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


# Pydantic schemas
class ReminderResponse(BaseModel):
    """Response schema cho reminder"""
    id: int
    note_id: int
    user_id: int
    reminder_time: datetime
    notification_type: str
    hours_before: Optional[int]
    message: str
    status: str
    is_sent: bool
    sent_at: Optional[datetime]
    original_event_time: Optional[datetime]
    snooze_until: Optional[datetime]
    created_utc: datetime
    updated_utc: datetime
    
    class Config:
        from_attributes = True


class CreateReminderRequest(BaseModel):
    """Request schema để tạo reminder thủ công"""
    note_id: int
    reminder_time: datetime
    notification_type: str  # 'before_hours' hoặc 'exact_time'
    hours_before: Optional[int] = None
    message: str


class SnoozeReminderRequest(BaseModel):
    """Request schema để snooze reminder"""
    snooze_minutes: int = 10


@router.get("/", response_model=List[ReminderResponse])
async def get_reminders(
    status: Optional[str] = Query(None, description="Filter by status: pending, sent, cancelled, snoozed"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lấy danh sách reminders của user
    
    Query params:
    - status: Filter theo status (optional)
    """
    logger.info(f"User {current_user.id} đang lấy danh sách reminders (status={status})")
    
    reminders = await ReminderService.get_user_reminders(
        db, 
        current_user.id,
        status=status
    )
    
    return reminders


@router.get("/pending", response_model=List[ReminderResponse])
async def get_pending_reminders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lấy tất cả pending reminders của user (chưa gửi)
    """
    logger.info(f"User {current_user.id} đang lấy pending reminders")
    
    reminders = await ReminderService.get_user_reminders(
        db,
        current_user.id,
        status="pending"
    )
    
    return reminders


@router.post("/", response_model=ReminderResponse, status_code=201)
async def create_reminder(
    request: CreateReminderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Tạo reminder thủ công (manual)
    
    Body:
    - note_id: ID của note
    - reminder_time: Thời gian nhắc nhở
    - notification_type: 'before_hours' hoặc 'exact_time'
    - hours_before: Số giờ trước (nếu type = before_hours)
    - message: Nội dung thông báo
    """
    logger.info(f"User {current_user.id} đang tạo reminder thủ công cho note {request.note_id}")
    
    # Validate notification_type
    if request.notification_type not in ["before_hours", "exact_time"]:
        raise HTTPException(
            status_code=400,
            detail="notification_type phải là 'before_hours' hoặc 'exact_time'"
        )
    
    # Validate hours_before nếu type = before_hours
    if request.notification_type == "before_hours" and not request.hours_before:
        raise HTTPException(
            status_code=400,
            detail="hours_before là bắt buộc khi notification_type = 'before_hours'"
        )
    
    # Tạo reminder
    reminder = Reminder(
        note_id=request.note_id,
        user_id=current_user.id,
        reminder_time=request.reminder_time,
        notification_type=request.notification_type,
        hours_before=request.hours_before,
        message=request.message,
        status="pending",
        is_sent=False
    )
    
    db.add(reminder)
    await db.commit()
    await db.refresh(reminder)
    
    logger.info(f"Đã tạo reminder #{reminder.id}")
    
    return reminder


@router.patch("/{reminder_id}/snooze", response_model=ReminderResponse)
async def snooze_reminder(
    reminder_id: int,
    request: SnoozeReminderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Snooze reminder (hoãn lại)
    
    Path params:
    - reminder_id: ID của reminder
    
    Body:
    - snooze_minutes: Số phút hoãn lại (default: 10)
    """
    logger.info(f"User {current_user.id} đang snooze reminder {reminder_id}")
    
    reminder = await ReminderService.snooze_reminder(
        db,
        reminder_id,
        snooze_minutes=request.snooze_minutes
    )
    
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder không tồn tại")
    
    # Check ownership
    if reminder.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền snooze reminder này")
    
    logger.info(f"Đã snooze reminder #{reminder_id} thêm {request.snooze_minutes} phút")
    
    return reminder


@router.patch("/{reminder_id}/cancel", response_model=dict)
async def cancel_reminder(
    reminder_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Hủy reminder
    
    Path params:
    - reminder_id: ID của reminder
    """
    logger.info(f"User {current_user.id} đang hủy reminder {reminder_id}")
    
    # Kiểm tra ownership trước
    from sqlalchemy import select
    result = await db.execute(
        select(Reminder).where(Reminder.id == reminder_id)
    )
    reminder = result.scalar_one_or_none()
    
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder không tồn tại")
    
    if reminder.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền hủy reminder này")
    
    success = await ReminderService.cancel_reminder(db, reminder_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Reminder không tồn tại")
    
    logger.info(f"Đã hủy reminder #{reminder_id}")
    
    return {"message": "Đã hủy reminder thành công", "reminder_id": reminder_id}


@router.delete("/{reminder_id}")
async def delete_reminder(
    reminder_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Xóa reminder hoàn toàn khỏi database
    
    Path params:
    - reminder_id: ID của reminder
    """
    logger.info(f"User {current_user.id} đang xóa reminder {reminder_id}")
    
    from sqlalchemy import select, delete
    
    # Kiểm tra ownership
    result = await db.execute(
        select(Reminder).where(Reminder.id == reminder_id)
    )
    reminder = result.scalar_one_or_none()
    
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder không tồn tại")
    
    if reminder.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Bạn không có quyền xóa reminder này")
    
    # Xóa
    await db.execute(
        delete(Reminder).where(Reminder.id == reminder_id)
    )
    await db.commit()
    
    logger.info(f"Đã xóa reminder #{reminder_id}")
    
    return {"message": "Đã xóa reminder thành công", "reminder_id": reminder_id}
