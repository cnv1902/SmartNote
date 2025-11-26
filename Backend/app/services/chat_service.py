"""
Chat Service - AI Chat với Context từ Notes
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
import logging

from app.models import ChatSession, ChatMessage, Note, User
from app.schemas import ChatMessageResponse
from app.services.ai_client import AIClientFactory
from app.services.search_service import SearchService
from app.utils.prompts import MULTISOURCE_CHAT_PROMPT
from app.config import settings


logger = logging.getLogger(__name__)


class ChatService:
    """Service xử lý AI chat với context từ notes"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_client = AIClientFactory.create_chat_client()
        self.search_service = SearchService(db)
    
    async def xu_ly_cau_hoi(
        self,
        user_id: int,
        question: str,
        session_id: Optional[int] = None,
        max_context_notes: int = 5
    ) -> Tuple[str, int, List[int]]:
        """
        Xử lý câu hỏi của user với context từ notes
        
        Args:
            user_id: ID của user
            question: Câu hỏi
            session_id: ID của chat session (optional, tạo mới nếu None)
            max_context_notes: Số notes tối đa dùng làm context
        
        Returns:
            Tuple (câu trả lời, session_id, danh sách note IDs dùng làm context)
        """
        logger.info(f"Xử lý câu hỏi cho user {user_id}: '{question[:50]}...'")
        
        # 1. Get or create chat session
        if session_id:
            session = await self._lay_session(user_id, session_id)
            if not session:
                # Session không tồn tại hoặc không phải của user
                session = await self._tao_session_moi(user_id)
        else:
            session = await self._tao_session_moi(user_id)
        
        # 2. Classify question type
        loai_cau_hoi = await self._phan_loai_cau_hoi(question)
        logger.info(f"Loại câu hỏi: {loai_cau_hoi}")
        
        # 3. Build context từ notes
        context_notes, note_ids = await self._xay_dung_context(
            user_id, question, loai_cau_hoi, max_context_notes
        )
        
        # 4. Get chat history
        lich_su_chat = await self._lay_lich_su_chat(session.id, limit=5)
        
        # 5. Build prompt với context
        prompt = await self._xay_dung_prompt(
            question, context_notes, lich_su_chat, loai_cau_hoi
        )
        
        # 6. Call LLM
        try:
            cau_tra_loi = await self.chat_client.chat_completion(
                prompt,
                temperature=0.7
            )
        except Exception as e:
            logger.error(f"Lỗi khi gọi LLM: {e}")
            cau_tra_loi = f"Xin lỗi, đã xảy ra lỗi khi xử lý câu hỏi: {str(e)}"
        
        # 7. Save messages
        await self._luu_message(session.id, question, "user")
        await self._luu_message(
            session.id, 
            cau_tra_loi, 
            "assistant",
            context_note_ids=note_ids
        )
        
        # 8. Update session
        session.updated_at = datetime.utcnow()
        await self.db.commit()
        
        logger.info(f"Đã trả lời câu hỏi, sử dụng {len(note_ids)} notes làm context")
        return cau_tra_loi, session.id, note_ids
    
    async def lay_danh_sach_sessions(
        self,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Lấy danh sách chat sessions của user
        
        Returns:
            Tuple (danh sách sessions, tổng số)
        """
        # Count
        count_query = select(func.count()).select_from(ChatSession).where(
            ChatSession.user_id == user_id
        )
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Get sessions
        query = select(ChatSession).where(
            ChatSession.user_id == user_id
        ).order_by(ChatSession.updated_at.desc()).limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        sessions = result.scalars().all()
        
        # Convert to dict với preview message
        sessions_data = []
        for session in sessions:
            # Get first message
            msg_query = select(ChatMessage).where(
                ChatMessage.session_id == session.id
            ).order_by(ChatMessage.created_at.asc()).limit(1)
            
            msg_result = await self.db.execute(msg_query)
            first_message = msg_result.scalar_one_or_none()
            
            sessions_data.append({
                "id": session.id,
                "created_at": session.created_at,
                "updated_at": session.updated_at,
                "message_count": len(session.messages) if session.messages else 0,
                "preview": first_message.content[:100] if first_message else "Trống"
            })
        
        return sessions_data, total
    
    async def lay_lich_su_session(
        self,
        user_id: int,
        session_id: int
    ) -> Optional[List[ChatMessageResponse]]:
        """
        Lấy lịch sử chat của một session
        
        Returns:
            Danh sách ChatMessageResponse hoặc None nếu session không tồn tại
        """
        # Verify ownership
        session = await self._lay_session(user_id, session_id)
        if not session:
            return None
        
        # Get messages
        query = select(ChatMessage).where(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.created_at.asc())
        
        result = await self.db.execute(query)
        messages = result.scalars().all()
        
        return [ChatMessageResponse.model_validate(msg) for msg in messages]
    
    async def xoa_session(
        self,
        user_id: int,
        session_id: int
    ) -> bool:
        """
        Xóa chat session
        
        Returns:
            True nếu xóa thành công, False nếu không tìm thấy
        """
        session = await self._lay_session(user_id, session_id)
        if not session:
            return False
        
        await self.db.delete(session)
        await self.db.commit()
        
        logger.info(f"Đã xóa chat session {session_id}")
        return True
    
    # ==================== PRIVATE METHODS ====================
    
    async def _tao_session_moi(self, user_id: int) -> ChatSession:
        """Tạo chat session mới"""
        session = ChatSession(user_id=user_id)
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        
        logger.info(f"Tạo chat session mới: {session.id}")
        return session
    
    async def _lay_session(
        self,
        user_id: int,
        session_id: int
    ) -> Optional[ChatSession]:
        """Lấy session với ownership check"""
        result = await self.db.execute(
            select(ChatSession).where(
                and_(
                    ChatSession.id == session_id,
                    ChatSession.user_id == user_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def _phan_loai_cau_hoi(self, question: str) -> str:
        """
        Phân loại câu hỏi
        
        Returns:
            Loại câu hỏi: general, financial, schedule, location, search
        """
        question_lower = question.lower()
        
        # Financial keywords
        financial_keywords = [
            "tiền", "chi phí", "giá", "mua", "bán", "thu", "chi",
            "hóa đơn", "thanh toán", "nợ", "lãi", "lỗ", "tổng chi",
            "tổng thu", "ngân sách", "đầu tư"
        ]
        
        # Schedule keywords
        schedule_keywords = [
            "khi nào", "lúc nào", "ngày nào", "hạn", "deadline",
            "họp", "cuộc họp", "sự kiện", "lịch", "hẹn", "gặp",
            "meeting", "event"
        ]
        
        # Location keywords
        location_keywords = [
            "ở đâu", "địa điểm", "nơi", "chỗ", "tại", "location",
            "gần", "xa", "đường", "phố", "quận", "thành phố"
        ]
        
        # Search keywords
        search_keywords = [
            "tìm", "tìm kiếm", "search", "có", "note", "ghi chú",
            "lưu", "viết", "ghi", "nào"
        ]
        
        # Check keywords
        if any(kw in question_lower for kw in financial_keywords):
            return "financial"
        elif any(kw in question_lower for kw in schedule_keywords):
            return "schedule"
        elif any(kw in question_lower for kw in location_keywords):
            return "location"
        elif any(kw in question_lower for kw in search_keywords):
            return "search"
        else:
            return "general"
    
    async def _xay_dung_context(
        self,
        user_id: int,
        question: str,
        loai_cau_hoi: str,
        max_notes: int
    ) -> Tuple[List[Dict[str, Any]], List[int]]:
        """
        Xây dựng context từ notes dựa trên question
        
        Returns:
            Tuple (danh sách note data, danh sách note IDs)
        """
        # Build filters dựa trên loại câu hỏi
        filters = {}
        
        if loai_cau_hoi == "financial":
            # Ưu tiên notes có financial data
            filters["categories"] = ["chi_tieu", "thu_nhap", "tai_chinh"]
        elif loai_cau_hoi == "schedule":
            # Ưu tiên notes có events
            pass  # TODO: Add event filter
        elif loai_cau_hoi == "location":
            # Ưu tiên notes có GPS
            filters["has_location"] = True
        
        # Hybrid search để tìm relevant notes
        search_results, _ = await self.search_service.tim_kiem_hybrid(
            user_id=user_id,
            query=question,
            filters=filters,
            limit=max_notes,
            offset=0,
            che_do="hybrid"
        )
        
        # Build context data
        context_notes = []
        note_ids = []
        
        for result in search_results:
            # Load full note để lấy extracted_data
            note_result = await self.db.execute(
                select(Note).where(Note.id == result.note_id)
            )
            note = note_result.scalar_one_or_none()
            
            if not note:
                continue
            
            context_notes.append({
                "id": note.id,
                "title": note.title,
                "content": note.clean_text_content or note.content,
                "ocr_text": note.ocr_text,
                "extracted_data": note.extracted_data,
                "created_at": note.created_at.isoformat(),
                "note_type": note.note_type,
                "has_image": note.image_url is not None
            })
            note_ids.append(note.id)
        
        logger.info(f"Xây dựng context với {len(context_notes)} notes")
        return context_notes, note_ids
    
    async def _lay_lich_su_chat(
        self,
        session_id: int,
        limit: int = 5
    ) -> List[Dict[str, str]]:
        """
        Lấy lịch sử chat gần nhất
        
        Returns:
            Danh sách {"role": "user|assistant", "content": "..."}
        """
        query = select(ChatMessage).where(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.created_at.desc()).limit(limit)
        
        result = await self.db.execute(query)
        messages = result.scalars().all()
        
        # Reverse để thứ tự tăng dần
        messages = list(reversed(messages))
        
        return [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in messages
        ]
    
    async def _xay_dung_prompt(
        self,
        question: str,
        context_notes: List[Dict[str, Any]],
        lich_su_chat: List[Dict[str, str]],
        loai_cau_hoi: str
    ) -> str:
        """
        Xây dựng prompt cho LLM với context
        """
        # Format context notes
        context_str = ""
        if context_notes:
            context_str = "\n\n".join([
                f"**Note {i+1} (ID: {note['id']}):**\n"
                f"Tiêu đề: {note['title']}\n"
                f"Loại: {note['note_type']}\n"
                f"Ngày tạo: {note['created_at']}\n"
                f"Nội dung: {note['content'][:500]}...\n"
                f"{'OCR Text: ' + note['ocr_text'][:200] + '...' if note.get('ocr_text') else ''}\n"
                f"{'Extracted Data: ' + str(note.get('extracted_data', {}))[:300] if note.get('extracted_data') else ''}"
                for i, note in enumerate(context_notes)
            ])
        else:
            context_str = "Không tìm thấy notes liên quan."
        
        # Format chat history
        history_str = ""
        if lich_su_chat:
            history_str = "\n".join([
                f"{msg['role'].upper()}: {msg['content']}"
                for msg in lich_su_chat[-3:]  # Only last 3 messages
            ])
        
        # Build final prompt
        prompt = f"""{MULTISOURCE_CHAT_PROMPT}

**LOẠI CÂU HỎI:** {loai_cau_hoi}

**LỊCH SỬ HỘI THOẠI GẦN ĐÂY:**
{history_str if history_str else "Không có lịch sử"}

**CONTEXT TỪ NOTES:**
{context_str}

**CÂU HỎI CỦA USER:**
{question}

**YÊU CẦU:**
- Trả lời bằng Tiếng Việt
- Dựa trên context từ notes
- Nếu không tìm thấy thông tin, nói rõ và đề xuất cách tìm
- Trích dẫn Note ID khi trả lời (ví dụ: "Theo Note 1...")
- Nếu là câu hỏi financial: tính toán cụ thể và tổng kết
- Nếu là câu hỏi schedule: liệt kê thời gian cụ thể
- Nếu là câu hỏi location: mô tả địa điểm rõ ràng
"""
        
        return prompt
    
    async def _luu_message(
        self,
        session_id: int,
        content: str,
        role: str,
        context_note_ids: Optional[List[int]] = None
    ) -> ChatMessage:
        """Lưu message vào database"""
        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            context_note_ids=context_note_ids
        )
        
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        
        return message
