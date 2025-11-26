"""
Events API Endpoints - Quản lý sự kiện từ notes
"""
from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

from app.database import get_db
from app.models import NoteEvent, User, Note
from app.schemas import (
    NoteEventCreate,
    NoteEventUpdate,
    NoteEventResponse,
    ErrorResponse
)
from app.utils.auth import get_current_user


router = APIRouter()


@router.get(
    "",
    response_model=List[NoteEventResponse]
)
async def lay_danh_sach_events(
    loai_event: Optional[str] = Query(None, description="deadline, meeting, reminder, custom"),
    sap_toi: bool = Query(False, description="Chỉ lấy events sắp tới (chưa qua)"),
    qua_han: bool = Query(False, description="Chỉ lấy events quá hạn"),
    chua_kich_hoat: bool = Query(False, description="Chỉ lấy events chưa triggered"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy danh sách events với filters
    
    - **loai_event**: Lọc theo loại (deadline, meeting, reminder, custom)
    - **sap_toi**: Chỉ lấy events chưa qua (event_time >= now)
    - **qua_han**: Chỉ lấy events quá hạn (event_time < now AND is_triggered=False)
    - **chua_kich_hoat**: Chỉ lấy events chưa triggered
    
    Returns events sorted theo event_time tăng dần
    """
    # Build query
    query = select(NoteEvent).join(Note).where(Note.user_id == current_user.id)
    
    # Filters
    if loai_event:
        query = query.where(NoteEvent.event_type == loai_event)
    
    now = datetime.utcnow()
    
    if sap_toi:
        query = query.where(NoteEvent.event_time >= now)
    
    if qua_han:
        query = query.where(
            and_(
                NoteEvent.event_time < now,
                NoteEvent.is_triggered == False
            )
        )
    
    if chua_kich_hoat:
        query = query.where(NoteEvent.is_triggered == False)
    
    # Sort, pagination
    query = query.order_by(NoteEvent.event_time.asc()).offset(offset).limit(limit)
    
    result = await db.execute(query)
    events = result.scalars().all()
    
    return [NoteEventResponse.model_validate(event) for event in events]


@router.get(
    "/upcoming",
    response_model=List[NoteEventResponse]
)
async def lay_events_sap_toi(
    so_ngay: int = Query(7, ge=1, le=30, description="Số ngày trong tương lai"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy events sắp tới trong N ngày
    
    - **so_ngay**: Số ngày tính từ hôm nay (default: 7)
    
    Returns events trong khoảng [now, now + N days] sorted theo event_time
    """
    now = datetime.utcnow()
    end_time = now + timedelta(days=so_ngay)
    
    result = await db.execute(
        select(NoteEvent)
        .join(Note)
        .where(
            and_(
                Note.user_id == current_user.id,
                NoteEvent.event_time >= now,
                NoteEvent.event_time <= end_time,
                NoteEvent.is_triggered == False
            )
        )
        .order_by(NoteEvent.event_time.asc())
    )
    events = result.scalars().all()
    
    return [NoteEventResponse.model_validate(event) for event in events]


@router.get(
    "/overdue",
    response_model=List[NoteEventResponse]
)
async def lay_events_qua_han(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy tất cả events quá hạn (event_time < now AND is_triggered = False)
    
    Returns events sorted theo event_time cũ nhất trước
    """
    now = datetime.utcnow()
    
    result = await db.execute(
        select(NoteEvent)
        .join(Note)
        .where(
            and_(
                Note.user_id == current_user.id,
                NoteEvent.event_time < now,
                NoteEvent.is_triggered == False
            )
        )
        .order_by(NoteEvent.event_time.asc())
    )
    events = result.scalars().all()
    
    return [NoteEventResponse.model_validate(event) for event in events]


@router.post(
    "",
    response_model=NoteEventResponse,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}}
)
async def tao_event_thu_cong(
    event_data: NoteEventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tạo event thủ công cho note
    
    - **note_id**: ID của note
    - **event_type**: Loại event (deadline, meeting, reminder, custom)
    - **event_time**: Thời gian event (ISO format)
    - **description**: Mô tả event (optional)
    """
    # Kiểm tra note tồn tại
    result = await db.execute(
        select(Note).where(
            and_(
                Note.id == event_data.note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy note"
        )
    
    # Tạo event
    event_moi = NoteEvent(
        note_id=event_data.note_id,
        event_type=event_data.event_type,
        event_time=event_data.event_time,
        description=event_data.description,
        is_triggered=False
    )
    
    db.add(event_moi)
    await db.commit()
    await db.refresh(event_moi)
    
    return NoteEventResponse.model_validate(event_moi)


@router.patch(
    "/{event_id}",
    response_model=NoteEventResponse,
    responses={404: {"model": ErrorResponse}}
)
async def cap_nhat_event(
    event_id: int,
    event_update: NoteEventUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cập nhật event
    
    - **event_id**: ID của event
    - **event_type**: Loại event mới (optional)
    - **event_time**: Thời gian event mới (optional)
    - **description**: Mô tả mới (optional)
    """
    # Load event với permission check
    result = await db.execute(
        select(NoteEvent)
        .join(Note)
        .where(
            and_(
                NoteEvent.id == event_id,
                Note.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy event"
        )
    
    # Update fields
    if event_update.event_type is not None:
        event.event_type = event_update.event_type
    
    if event_update.event_time is not None:
        event.event_time = event_update.event_time
    
    if event_update.description is not None:
        event.description = event_update.description
    
    await db.commit()
    await db.refresh(event)
    
    return NoteEventResponse.model_validate(event)


@router.post(
    "/{event_id}/trigger",
    response_model=NoteEventResponse,
    responses={404: {"model": ErrorResponse}}
)
async def danh_dau_event_da_kich_hoat(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Đánh dấu event đã triggered (ví dụ: đã gửi reminder, hoàn thành deadline)
    
    - **event_id**: ID của event
    
    Set is_triggered = True, triggered_at = now
    """
    # Load event với permission check
    result = await db.execute(
        select(NoteEvent)
        .join(Note)
        .where(
            and_(
                NoteEvent.id == event_id,
                Note.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy event"
        )
    
    event.is_triggered = True
    event.triggered_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(event)
    
    return NoteEventResponse.model_validate(event)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}}
)
async def xoa_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Xóa event
    
    - **event_id**: ID của event
    """
    # Load event với permission check
    result = await db.execute(
        select(NoteEvent)
        .join(Note)
        .where(
            and_(
                NoteEvent.id == event_id,
                Note.user_id == current_user.id
            )
        )
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy event"
        )
    
    await db.delete(event)
    await db.commit()
    
    return None
