"""
Chat API Endpoints - AI Chat với context
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.database import get_db
from app.models import User, ChatSession
from app.schemas import (
    ChatRequest,
    ChatResponse,
    ChatSessionResponse,
    ChatMessageResponse,
    ErrorResponse
)
from app.utils.auth import get_current_user
from app.services.chat_service import ChatService


router = APIRouter()


@router.post(
    "",
    response_model=ChatResponse,
    responses={400: {"model": ErrorResponse}}
)
async def chat_voi_ai(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Chat với AI sử dụng context từ notes
    
    - **question**: Câu hỏi của user
    - **session_id**: ID của chat session (optional, tạo mới nếu không có)
    - **max_context_notes**: Số notes tối đa dùng làm context (default: 5)
    
    Returns:
        - answer: Câu trả lời từ AI
        - session_id: ID của chat session
        - context_note_ids: Danh sách note IDs được dùng làm context
        - question: Câu hỏi gốc
    """
    chat_service = ChatService(db)
    
    # Process question
    answer, session_id, context_note_ids = await chat_service.xu_ly_cau_hoi(
        user_id=current_user.id,
        question=chat_request.question,
        session_id=chat_request.session_id,
        max_context_notes=chat_request.max_context_notes
    )
    
    return ChatResponse(
        answer=answer,
        session_id=session_id,
        context_note_ids=context_note_ids,
        question=chat_request.question
    )


@router.get(
    "/sessions",
    response_model=List[ChatSessionResponse]
)
async def lay_danh_sach_chat_sessions(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy danh sách chat sessions của user
    
    - **limit**: Số sessions tối đa (default: 20)
    - **offset**: Offset cho pagination (default: 0)
    
    Returns danh sách ChatSessionResponse với preview message đầu tiên
    """
    chat_service = ChatService(db)
    
    sessions, total = await chat_service.lay_danh_sach_sessions(
        user_id=current_user.id,
        limit=limit,
        offset=offset
    )
    
    return [
        ChatSessionResponse(
            id=s["id"],
            created_at=s["created_at"],
            updated_at=s["updated_at"],
            message_count=s["message_count"],
            preview=s["preview"]
        )
        for s in sessions
    ]


@router.get(
    "/sessions/{session_id}",
    response_model=List[ChatMessageResponse],
    responses={404: {"model": ErrorResponse}}
)
async def lay_lich_su_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy lịch sử chat của một session
    
    - **session_id**: ID của chat session
    
    Returns danh sách ChatMessageResponse sorted theo thời gian tạo
    """
    chat_service = ChatService(db)
    
    messages = await chat_service.lay_lich_su_session(
        user_id=current_user.id,
        session_id=session_id
    )
    
    if messages is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy chat session"
        )
    
    return messages


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse}}
)
async def xoa_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Xóa chat session
    
    - **session_id**: ID của chat session
    
    Xóa tất cả messages trong session (cascade)
    """
    chat_service = ChatService(db)
    
    success = await chat_service.xoa_session(
        user_id=current_user.id,
        session_id=session_id
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy chat session"
        )
    
    return None
