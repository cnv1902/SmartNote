"""
Tags API Endpoints - Quản lý tags
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from app.database import get_db
from app.models import Tag, User, Note, NoteTag
from app.schemas import TagCreate, TagUpdate, TagResponse, ErrorResponse
from app.utils.auth import get_current_user


router = APIRouter()


@router.get(
    "",
    response_model=List[TagResponse]
)
async def lay_danh_sach_tags(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy tất cả tags của user hiện tại
    
    Returns danh sách tags sorted theo tên
    """
    result = await db.execute(
        select(Tag)
        .where(Tag.user_id == current_user.id)
        .order_by(Tag.name.asc())
    )
    tags = result.scalars().all()
    
    return [TagResponse.model_validate(tag) for tag in tags]


@router.post(
    "",
    response_model=TagResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}}
)
async def tao_tag_moi(
    tag_data: TagCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tạo tag mới
    
    - **name**: Tên tag (unique per user)
    - **color**: Màu hex (default: #3366FF)
    """
    # Kiểm tra tên tag đã tồn tại
    result = await db.execute(
        select(Tag).where(
            and_(
                Tag.user_id == current_user.id,
                Tag.name == tag_data.name
            )
        )
    )
    tag_ton_tai = result.scalar_one_or_none()
    
    if tag_ton_tai:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tag '{tag_data.name}' đã tồn tại"
        )
    
    # Tạo tag mới
    tag_moi = Tag(
        user_id=current_user.id,
        name=tag_data.name,
        color=tag_data.color
    )
    
    db.add(tag_moi)
    await db.commit()
    await db.refresh(tag_moi)
    
    return TagResponse.model_validate(tag_moi)


@router.patch(
    "/{tag_id}",
    response_model=TagResponse,
    responses={404: {"model": ErrorResponse}}
)
async def cap_nhat_tag(
    tag_id: int,
    tag_update: TagUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cập nhật tag
    
    - **tag_id**: ID của tag
    - **name**: Tên mới (optional)
    - **color**: Màu mới (optional)
    """
    # Load tag
    result = await db.execute(
        select(Tag).where(
            and_(
                Tag.id == tag_id,
                Tag.user_id == current_user.id
            )
        )
    )
    tag = result.scalar_one_or_none()
    
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tag"
        )
    
    # Kiểm tra tên mới có bị trùng không
    if tag_update.name and tag_update.name != tag.name:
        result = await db.execute(
            select(Tag).where(
                and_(
                    Tag.user_id == current_user.id,
                    Tag.name == tag_update.name
                )
            )
        )
        tag_trung = result.scalar_one_or_none()
        
        if tag_trung:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tag '{tag_update.name}' đã tồn tại"
            )
        
        tag.name = tag_update.name
    
    if tag_update.color:
        tag.color = tag_update.color
    
    await db.commit()
    await db.refresh(tag)
    
    return TagResponse.model_validate(tag)


@router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}}
)
async def xoa_tag(
    tag_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Xóa tag
    
    - **tag_id**: ID của tag
    
    Sẽ xóa tất cả references trong note_tags (cascade)
    """
    result = await db.execute(
        select(Tag).where(
            and_(
                Tag.id == tag_id,
                Tag.user_id == current_user.id
            )
        )
    )
    tag = result.scalar_one_or_none()
    
    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tag"
        )
    
    await db.delete(tag)
    await db.commit()
    
    return None


@router.post(
    "/{note_id}/tags",
    response_model=List[TagResponse],
    responses={404: {"model": ErrorResponse}}
)
async def them_tags_vao_note(
    note_id: int,
    tag_ids: List[int],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Thêm tags vào note
    
    - **note_id**: ID của note
    - **tag_ids**: Danh sách tag IDs cần thêm
    
    Returns danh sách tags của note sau khi thêm
    """
    # Kiểm tra note tồn tại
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
            detail="Không tìm thấy note"
        )
    
    # Lấy tags của user
    result = await db.execute(
        select(Tag).where(
            and_(
                Tag.user_id == current_user.id,
                Tag.id.in_(tag_ids)
            )
        )
    )
    tags = result.scalars().all()
    
    # Thêm tags vào note (skip nếu đã tồn tại)
    for tag in tags:
        # Kiểm tra đã có chưa
        result = await db.execute(
            select(NoteTag).where(
                and_(
                    NoteTag.note_id == note_id,
                    NoteTag.tag_id == tag.id
                )
            )
        )
        da_co = result.scalar_one_or_none()
        
        if not da_co:
            note_tag = NoteTag(note_id=note_id, tag_id=tag.id)
            db.add(note_tag)
    
    await db.commit()
    
    # Load lại tags của note
    await db.refresh(note, ["tags"])
    
    return [TagResponse.model_validate(tag) for tag in note.tags]


@router.delete(
    "/{note_id}/tags/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}}
)
async def xoa_tag_khoi_note(
    note_id: int,
    tag_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Xóa tag khỏi note
    
    - **note_id**: ID của note
    - **tag_id**: ID của tag cần xóa
    """
    # Kiểm tra note tồn tại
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
            detail="Không tìm thấy note"
        )
    
    # Xóa relationship
    result = await db.execute(
        select(NoteTag).where(
            and_(
                NoteTag.note_id == note_id,
                NoteTag.tag_id == tag_id
            )
        )
    )
    note_tag = result.scalar_one_or_none()
    
    if note_tag:
        await db.delete(note_tag)
        await db.commit()
    
    return None
