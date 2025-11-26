"""
Notes API Endpoints - CRUD cho ghi chú
"""
from typing import Optional, List
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
import logging

from app.database import get_db
from app.models import Note, User, Tag
from app.schemas import (
    NoteCreate, NoteUpdate, NoteResponse, NoteListResponse,
    ErrorResponse
)
from app.utils.auth import get_current_user
from app.services.note_service import note_service
from app.services.storage import storage_service


router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}},
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "tieu_de": {"type": "string", "description": "Tiêu đề ghi chú"},
                            "noi_dung": {"type": "string", "description": "Nội dung HTML từ React Quill"},
                            "file_anh": {"type": "string", "format": "binary", "description": "File ảnh (optional)"}
                        }
                    }
                },
                "application/json": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "content": {"type": "string"}
                        }
                    }
                }
            }
        }
    }
)
async def tao_note_moi(
    background_tasks: BackgroundTasks,
    request: Request,
    tieu_de: Optional[str] = Form(None, description="Tiêu đề ghi chú"),
    noi_dung: Optional[str] = Form(None, description="Nội dung HTML từ React Quill"),
    file_anh: Optional[UploadFile] = File(None, description="File ảnh (optional)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tạo ghi chú mới với xử lý đa nguồn
    
    - **tieu_de**: Tiêu đề ghi chú (bắt buộc)
    - **noi_dung**: Nội dung HTML từ React Quill (có thể chứa ảnh embedded)
    - **file_anh**: File ảnh upload riêng (optional)
    
    **Xử lý:**
    1. Tạo note cơ bản
    2. Lưu ảnh (nếu có)
    3. Background: Extract metadata, OCR, AI analysis, embedding
    """
    # Support JSON payload (API clients) as well as multipart/form-data from the UI
    if request.headers.get("content-type", "").startswith("application/json"):
        body = await request.json()
        # Accept English keys (title/content) or Vietnamese (tieu_de/noi_dung)
        tieu_de = body.get("title") or body.get("tieu_de")
        noi_dung = body.get("content") or body.get("noi_dung")
        file_anh = None

    # Validate required fields
    if not tieu_de or not noi_dung:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tiêu đề và nội dung là bắt buộc"
        )

    # Tạo note
    note_moi = await note_service.tao_note(
        db=db,
        user_id=current_user.id,
        tieu_de=tieu_de,
        noi_dung_html=noi_dung,
        file_anh=file_anh
    )
    
    # Trigger background processing
    # NOTE: Không thể truyền db session vào background task vì session đã commit/close
    # Background task phải tạo session riêng
    note_id_for_bg = note_moi.id
    
    async def xu_ly_background_wrapper():
        from app.database import async_session_maker
        async with async_session_maker() as bg_session:
            try:
                await note_service.xu_ly_note_background(bg_session, note_id_for_bg)
            except Exception as e:
                logger.error(f"Lỗi background processing note {note_id_for_bg}: {e}")
    
    background_tasks.add_task(xu_ly_background_wrapper)
    
    # Load relationships để return
    await db.refresh(note_moi, ["tags"])
    
    # Build response
    response = NoteResponse.model_validate(note_moi)
    if note_moi.image_filename:
        response.image_url = storage_service.get_image_url(note_moi.image_filename)
    
    return response


@router.get(
    "",
    response_model=NoteListResponse
)
async def lay_danh_sach_notes(
    page: int = Query(1, ge=1, description="Số trang"),
    page_size: int = Query(20, ge=1, le=100, description="Số items mỗi trang"),
    search: Optional[str] = Query(None, description="Tìm kiếm theo tiêu đề/nội dung"),
    tags: Optional[str] = Query(None, description="Filter theo tags (comma-separated IDs)"),
    categories: Optional[str] = Query(None, description="Filter theo categories (comma-separated)"),
    note_type: Optional[str] = Query(None, description="Filter theo note_type"),
    is_pinned: Optional[bool] = Query(None, description="Filter notes đã pin"),
    is_archived: Optional[bool] = Query(None, description="Filter notes archived"),
    tu_ngay: Optional[date] = Query(None, description="Filter từ ngày"),
    den_ngay: Optional[date] = Query(None, description="Filter đến ngày"),
    sap_xep: str = Query("updated_utc", description="Sắp xếp theo (created_utc, updated_utc, title)"),
    thu_tu: str = Query("desc", description="Thứ tự (asc, desc)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy danh sách ghi chú với pagination và filters
    
    **Filters:**
    - search: Tìm kiếm full-text
    - tags: Filter theo tag IDs (ví dụ: "1,2,3")
    - categories: Filter theo categories (ví dụ: "công-việc,cá-nhân")
    - note_type: text, image, mixed
    - is_pinned: true/false
    - is_archived: true/false
    - tu_ngay, den_ngay: Date range
    
    **Sort:**
    - sap_xep: created_utc, updated_utc, title
    - thu_tu: asc, desc
    """
    # Build query with eager loading to prevent async lazy-load issues
    query = select(Note).options(selectinload(Note.tags)).where(Note.user_id == current_user.id)
    
    # Filters
    if search:
        tim_kiem_pattern = f"%{search}%"
        query = query.where(
            or_(
                Note.title.ilike(tim_kiem_pattern),
                Note.clean_text_content.ilike(tim_kiem_pattern),
                Note.ocr_text.ilike(tim_kiem_pattern)
            )
        )
    
    if tags:
        tag_ids = [int(tid.strip()) for tid in tags.split(",") if tid.strip().isdigit()]
        if tag_ids:
            # Join với note_tags
            from app.models import NoteTag
            query = query.join(NoteTag).where(NoteTag.tag_id.in_(tag_ids))
    
    if categories:
        danh_muc_list = [c.strip() for c in categories.split(",") if c.strip()]
        if danh_muc_list:
            # Filter JSONB field
            from sqlalchemy.dialects.postgresql import JSONB
            query = query.where(
                Note.extracted_data['categories'].astext.op('?|')(danh_muc_list)
            )
    
    if note_type:
        query = query.where(Note.note_type == note_type)
    
    if is_pinned is not None:
        query = query.where(Note.is_pinned == is_pinned)
    
    if is_archived is not None:
        query = query.where(Note.is_archived == is_archived)
    
    if tu_ngay:
        query = query.where(Note.created_utc >= tu_ngay)
    
    if den_ngay:
        query = query.where(Note.created_utc <= den_ngay)
    
    # Sorting
    cot_sap_xep = getattr(Note, sap_xep, Note.updated_utc)
    if thu_tu.lower() == "asc":
        query = query.order_by(cot_sap_xep.asc())
    else:
        query = query.order_by(cot_sap_xep.desc())
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    tong_so = total_result.scalar() or 0
    
    # Pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    # Execute
    result = await db.execute(query)
    cac_note = result.scalars().all()
    
    # Build response
    items = []
    for note in cac_note:
        note_response = NoteResponse.model_validate(note)
        if note.image_filename:
            note_response.image_url = storage_service.get_image_url(note.image_filename)
        items.append(note_response)
    
    return NoteListResponse(
        items=items,
        total=tong_so,
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < tong_so
    )


@router.get(
    "/{note_id}",
    response_model=NoteResponse,
    responses={404: {"model": ErrorResponse}}
)
async def lay_chi_tiet_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy chi tiết một ghi chú
    
    - **note_id**: ID của ghi chú
    """
    result = await db.execute(
        select(Note)
        .options(selectinload(Note.tags))
        .where(
            and_(
                Note.id == note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ghi chú"
        )
    
    # Load relationships
    await db.refresh(note, ["tags"])
    
    response = NoteResponse.model_validate(note)
    if note.image_filename:
        response.image_url = storage_service.get_image_url(note.image_filename)
    
    return response


@router.patch(
    "/{note_id}",
    response_model=NoteResponse,
    responses={404: {"model": ErrorResponse}}
)
async def cap_nhat_note(
    note_id: int,
    background_tasks: BackgroundTasks,
    cap_nhat: NoteUpdate,
    re_process: bool = Query(False, description="Có xử lý lại AI/embedding không"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cập nhật ghi chú
    
    - **note_id**: ID của ghi chú
    - **cap_nhat**: Dữ liệu cần cập nhật
    - **re_process**: Nếu true, sẽ xử lý lại AI extraction và embedding
    """
    # Load note
    result = await db.execute(
        select(Note)
        .options(selectinload(Note.tags))
        .where(
            and_(
                Note.id == note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ghi chú"
        )
    
    # Cập nhật
    note_da_cap_nhat = await note_service.cap_nhat_note(
        db=db,
        note=note,
        tieu_de=cap_nhat.title,
        noi_dung=cap_nhat.content,
        is_pinned=cap_nhat.is_pinned,
        is_archived=cap_nhat.is_archived,
        re_process=re_process
    )
    
    # Re-process nếu cần
    if re_process and note_da_cap_nhat.extraction_status == "pending":
        note_id_for_bg = note_da_cap_nhat.id
        
        async def xu_ly_background_wrapper():
            from app.database import async_session_maker
            async with async_session_maker() as bg_session:
                try:
                    await note_service.xu_ly_note_background(bg_session, note_id_for_bg)
                except Exception as e:
                    logger.error(f"Lỗi background processing note {note_id_for_bg}: {e}")
        
        background_tasks.add_task(xu_ly_background_wrapper)
    
    # Build response
    await db.refresh(note_da_cap_nhat, ["tags"])
    response = NoteResponse.model_validate(note_da_cap_nhat)
    if note_da_cap_nhat.image_filename:
        response.image_url = storage_service.get_image_url(note_da_cap_nhat.image_filename)
    
    return response


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}}
)
async def xoa_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Xóa ghi chú
    
    - **note_id**: ID của ghi chú
    
    Sẽ xóa cả ảnh và tất cả relationships (cascade)
    """
    # Load note
    result = await db.execute(
        select(Note)
        .options(selectinload(Note.tags))
        .where(
            and_(
                Note.id == note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ghi chú"
        )
    
    # Xóa
    await note_service.xoa_note(db, note)
    
    return None


@router.post(
    "/{note_id}/pin",
    response_model=NoteResponse,
    responses={404: {"model": ErrorResponse}}
)
async def pin_unpin_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Pin/Unpin ghi chú (toggle)
    
    - **note_id**: ID của ghi chú
    """
    result = await db.execute(
        select(Note).where(
            and_(
                Note.id == note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ghi chú"
        )
    
    # Toggle pin
    note.is_pinned = not note.is_pinned
    await db.commit()
    await db.refresh(note)
    
    response = NoteResponse.model_validate(note)
    if note.image_filename:
        response.image_url = storage_service.get_image_url(note.image_filename)
    
    return response


@router.post(
    "/{note_id}/archive",
    response_model=NoteResponse,
    responses={404: {"model": ErrorResponse}}
)
async def archive_unarchive_note(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Archive/Unarchive ghi chú (toggle)
    
    - **note_id**: ID của ghi chú
    """
    result = await db.execute(
        select(Note).where(
            and_(
                Note.id == note_id,
                Note.user_id == current_user.id
            )
        )
    )
    note = result.scalar_one_or_none()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ghi chú"
        )
    
    # Toggle archive
    note.is_archived = not note.is_archived
    await db.commit()
    await db.refresh(note)
    
    response = NoteResponse.model_validate(note)
    if note.image_filename:
        response.image_url = storage_service.get_image_url(note.image_filename)
    
    return response
