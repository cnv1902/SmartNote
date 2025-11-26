"""
Note Service - Business logic cho xử lý ghi chú đa nguồn
"""
import re
import json
import base64
from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import UploadFile
import logging

from app.models import Note, User
from app.services.ai_client import AIClientFactory
from app.services.image_processor import image_processor
from app.services.storage import storage_service
from app.services.reminder_service import ReminderService
from app.utils.prompts import MULTISOURCE_ANALYSIS_PROMPT
from app.config import settings


logger = logging.getLogger(__name__)


class NoteService:
    """Service xử lý business logic cho Notes"""
    
    async def tao_note(
        self,
        db: AsyncSession,
        user_id: int,
        tieu_de: str,
        noi_dung_html: str,
        file_anh: Optional[UploadFile] = None
    ) -> Note:
        """
        Tạo note mới với xử lý đa nguồn
        
        Args:
            db: Database session
            user_id: ID người dùng
            tieu_de: Tiêu đề note
            noi_dung_html: Nội dung HTML từ React Quill
            file_anh: File ảnh upload (optional)
            
        Returns:
            Note object đã tạo
        """
        logger.info(f"Bắt đầu tạo note cho user {user_id}: {tieu_de}")
        
        # Bước 1: Tạo note cơ bản
        note_moi = Note(
            user_id=user_id,
            title=tieu_de,
            content=noi_dung_html,
            extraction_status="pending"
        )
        
        db.add(note_moi)
        await db.flush()  # Lấy note.id
        
        # Bước 2: Xử lý ảnh từ nhiều nguồn
        ten_file_anh = None
        
        # 2a. Xử lý ảnh upload riêng
        if file_anh:
            ten_file_anh = await storage_service.save_image(file_anh, user_id)
            note_moi.image_filename = ten_file_anh
            logger.info(f"Đã lưu ảnh upload: {ten_file_anh}")
        
        # 2b. Trích xuất ảnh từ HTML content
        anh_tu_html = await self.trich_xuat_anh_tu_html(
            noi_dung_html, 
            user_id, 
            note_moi.id
        )
        if anh_tu_html and not ten_file_anh:
            note_moi.image_filename = anh_tu_html
            ten_file_anh = anh_tu_html
            logger.info(f"Đã trích xuất ảnh từ HTML: {ten_file_anh}")
        
        # Bước 3: Làm sạch HTML → clean_text_content (trigger sẽ làm, nhưng làm sẵn)
        note_moi.clean_text_content = self.lam_sach_html(noi_dung_html)
        
        # Bước 4: Xác định note_type
        if ten_file_anh:
            if note_moi.clean_text_content and len(note_moi.clean_text_content.strip()) > 10:
                note_moi.note_type = "mixed"
            else:
                note_moi.note_type = "image"
        else:
            note_moi.note_type = "text"
        
        await db.commit()
        await db.refresh(note_moi)
        
        logger.info(f"Note {note_moi.id} đã tạo, type: {note_moi.note_type}")
        
        return note_moi
    
    async def xu_ly_note_background(
        self,
        db: AsyncSession,
        note_id: int
    ):
        """
        Xử lý note trong background: Image → Metadata → OCR → AI → Embedding
        
        Args:
            db: Database session
            note_id: ID của note cần xử lý
        """
        logger.info(f"Bắt đầu xử lý background cho note {note_id}")
        
        # Load note
        result = await db.execute(select(Note).where(Note.id == note_id))
        note = result.scalar_one_or_none()
        
        if not note:
            logger.error(f"Không tìm thấy note {note_id}")
            return
        
        try:
            note.extraction_status = "processing"
            await db.commit()
            
            # Pipeline xử lý
            # 1. Xử lý ảnh nếu có
            if note.image_filename:
                await self._xu_ly_anh(db, note)
            
            # 2. AI extraction
            await self._trich_xuat_du_lieu_ai(db, note)
            
            # 3. Tạo embedding
            await self._tao_embedding(db, note)
            
            note.extraction_status = "completed"
            logger.info(f"Hoàn thành xử lý note {note_id}")
            
        except Exception as e:
            note.extraction_status = "failed"
            logger.error(f"Lỗi xử lý note {note_id}: {str(e)}", exc_info=True)
        
        finally:
            await db.commit()
    
    async def _vision_ocr(self, image_path: Path) -> str:
        """
        OCR sử dụng Vision AI (Gemini/GPT)
        
        Returns:
            Extracted text from image
        """
        try:
            from PIL import Image
            import google.generativeai as genai
            
            if settings.API_EXTRACT_NAME == "GEMINI" or settings.API_EXTRACT_NAME == "GOOGLE_CLOUD_VERSION":
                # Gemini Vision OCR
                genai.configure(api_key=settings.get_extraction_api_key())
                model = genai.GenerativeModel(settings.MODEL_EXTRACT)
                
                img = Image.open(image_path)
                
                ocr_prompt = """Phân tích hình ảnh này và trích xuất TẤT CẢ văn bản bạn nhìn thấy.

QUY TẮC:
- Trích xuất văn bản chính xác như đã thấy, giữ nguyên định dạng và ngắt dòng
- Nếu là lịch/thời khóa biểu: trích xuất tất cả cột và hàng
- Nếu là hóa đơn: trích xuất tên mặt hàng, giá, tổng cộng
- Nếu là tài liệu: trích xuất tất cả đoạn văn
- Chỉ trả về văn bản đã trích xuất, KHÔNG giải thích

Văn bản trích xuất:"""
                
                response = await model.generate_content_async([ocr_prompt, img])
                return response.text.strip()
                
            elif settings.API_EXTRACT_NAME == "GPT":
                # GPT-4V OCR
                import base64
                from openai import AsyncOpenAI
                
                client = AsyncOpenAI(api_key=settings.get_extraction_api_key())
                
                with open(image_path, "rb") as f:
                    img_b64 = base64.b64encode(f.read()).decode()
                
                ocr_prompt = """Analyze this image and extract ALL text content you see.

RULES:
- Extract text exactly as shown, preserving formatting and line breaks
- If it's a schedule/timetable: extract all columns and rows
- If it's a receipt: extract item names, prices, total
- If it's a document: extract all paragraphs
- Return ONLY the extracted text, NO explanations

Extracted text:"""
                
                response = await client.chat.completions.create(
                    model=settings.MODEL_EXTRACT,
                    messages=[{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": ocr_prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}}
                        ]
                    }],
                    temperature=0.0,
                    max_tokens=2000
                )
                
                return response.choices[0].message.content.strip()
            else:
                logger.warning(f"Provider {settings.API_EXTRACT_NAME} không hỗ trợ vision OCR, fallback về text-only")
                return ""
                
        except Exception as e:
            logger.error(f"Lỗi vision OCR: {str(e)}", exc_info=True)
            return ""
    
    async def _xu_ly_anh(self, db: AsyncSession, note: Note):
        """Xử lý ảnh: Extract metadata, OCR"""
        logger.info(f"Xử lý ảnh cho note {note.id}")
        
        # Lấy đường dẫn ảnh local
        duong_dan_anh = storage_service.get_local_path(note.image_filename)
        if not duong_dan_anh or not duong_dan_anh.exists():
            logger.warning(f"Không tìm thấy file ảnh: {note.image_filename}")
            return
        
        # 1. Extract metadata (EXIF, GPS, colors)
        try:
            metadata = await image_processor.extract_metadata(duong_dan_anh)
            note.image_metadata = metadata
            logger.info(f"Đã extract metadata: {len(metadata)} fields")
        except Exception as e:
            logger.error(f"Lỗi extract metadata: {str(e)}")
        
        # 2. OCR - Dùng AI Vision hoặc Tesseract tùy provider
        if settings.API_EXTRACT_NAME == "LOCAL" or settings.MODEL_EXTRACT.lower() == "local":
            # LOCAL: Dùng Tesseract OCR
            try:
                ocr_text, ocr_confidence = await image_processor.perform_ocr(
                    duong_dan_anh,
                    engine="tesseract"
                )
                note.ocr_text = ocr_text
                note.ocr_confidence = float(ocr_confidence) if ocr_confidence else None
                
                if ocr_text:
                    logger.info(f"Tesseract OCR thành công: {len(ocr_text)} ký tự, confidence: {ocr_confidence}")
                else:
                    logger.info("Tesseract OCR không trích xuất được text")
                    
            except Exception as e:
                logger.error(f"Lỗi Tesseract OCR: {str(e)}")
        else:
            # Vision models: Dùng GEMINI/GPT để OCR từ ảnh
            logger.info(f"Sử dụng {settings.API_EXTRACT_NAME} Vision để OCR")
            try:
                # OCR with vision model
                ocr_text = await self._vision_ocr(duong_dan_anh)
                
                note.ocr_text = ocr_text
                note.ocr_confidence = 0.95  # Vision models are reliable
                
                if note.ocr_text:
                    logger.info(f"{settings.API_EXTRACT_NAME} OCR thành công: {len(note.ocr_text)} ký tự")
                else:
                    logger.info(f"{settings.API_EXTRACT_NAME} OCR không trích xuất được text")
                    
            except Exception as e:
                logger.error(f"Lỗi {settings.API_EXTRACT_NAME} OCR: {str(e)}")
        
        await db.commit()
    
    async def _trich_xuat_du_lieu_ai(self, db: AsyncSession, note: Note):
        """Sử dụng LLM để trích xuất dữ liệu có cấu trúc"""
        logger.info(f"Bắt đầu AI extraction cho note {note.id}")
        
        try:
            # Chuẩn bị input cho LLM
            du_lieu_dau_vao = {
                "title": note.title,
                "clean_text_content": note.clean_text_content or "",
                "ocr_text": note.ocr_text or "",
                "image_metadata": json.dumps(note.image_metadata or {}, ensure_ascii=False),
                "note_type": note.note_type
            }
            
            # Format prompt
            prompt = MULTISOURCE_ANALYSIS_PROMPT.format(**du_lieu_dau_vao)
            
            # LUÔN dùng API_CHAT_NAME để tạo structured JSON từ text
            # (ocr_text đã được extract bởi API_EXTRACT_NAME hoặc Tesseract ở bước trước)
            logger.info(f"Sử dụng {settings.API_CHAT_NAME} để tạo structured JSON")
            
            chat_client = AIClientFactory.get_chat_client()
            content = await chat_client.chat_completion([
                {"role": "system", "content": "Bạn là trợ lý phân tích dữ liệu. Trả lời bằng JSON hợp lệ, không thêm văn bản ngoài JSON."},
                {"role": "user", "content": prompt}
            ], model=settings.MODEL_CHAT, temperature=0.2)
            
            try:
                ket_qua = json.loads(content)
            except Exception as e:
                logger.error(f"Lỗi parse JSON từ chat model: {str(e)}")
                # Fallback: dùng extraction client
                extraction_client = AIClientFactory.get_extraction_client()
                ket_qua = await extraction_client.extract_structured_data(prompt)
            
            note.extracted_data = ket_qua
            note.ai_model_version = settings.MODEL_CHAT
            
            logger.info(f"AI extraction thành công, confidence: {note.extracted_data.get('confidence', 'N/A')}")
            
            # Tự động tạo reminders nếu có meeting_date và meeting_time
            try:
                reminders = await ReminderService.create_reminders_from_note(
                    db, note, note.extracted_data
                )
                if reminders:
                    logger.info(f"Đã tạo {len(reminders)} reminders cho note {note.id}")
            except Exception as reminder_err:
                logger.error(f"Lỗi tạo reminders: {str(reminder_err)}", exc_info=True)
                # Không raise - reminder không critical
            
        except Exception as e:
            logger.error(f"Lỗi AI extraction: {str(e)}", exc_info=True)
            raise
        
        await db.commit()
    
    async def _tao_embedding(self, db: AsyncSession, note: Note):
        """Tạo embedding vector từ combined content"""
        logger.info(f"Tạo embedding cho note {note.id}")
        
        try:
            # Kết hợp tất cả text sources
            noi_dung_ket_hop = self._ket_hop_noi_dung_cho_embedding(note)
            
            if not noi_dung_ket_hop.strip():
                logger.warning(f"Không có content để tạo embedding cho note {note.id}")
                return
            
            # Gọi embedding API
            ai_client = AIClientFactory.get_embedding_client()
            embedding_vector = await ai_client.generate_embedding(noi_dung_ket_hop)
            
            # Store embedding as-is (dynamic dimension)
            # No normalization needed - JSONB supports any array length
            note.embedding = embedding_vector
            logger.info(f"Đã tạo embedding: {len(embedding_vector)} dimensions")
            
        except Exception as e:
            logger.error(f"Lỗi tạo embedding: {str(e)}", exc_info=True)
            # Không raise - embedding không critical
        
        await db.commit()
    
    def _ket_hop_noi_dung_cho_embedding(self, note: Note) -> str:
        """Kết hợp tất cả text sources cho embedding"""
        cac_phan = []
        
        # Tiêu đề (quan trọng nhất)
        if note.title:
            cac_phan.append(f"Tiêu đề: {note.title}")
        
        # Clean text content
        if note.clean_text_content:
            cac_phan.append(f"Nội dung: {note.clean_text_content}")
        
        # OCR text
        if note.ocr_text:
            cac_phan.append(f"Text từ ảnh: {note.ocr_text}")
        
        # Extracted entities (nếu có)
        if note.extracted_data and "entities" in note.extracted_data:
            entities = note.extracted_data["entities"]
            
            # Locations
            if "locations" in entities:
                dia_diem = [loc.get("name", "") for loc in entities["locations"]]
                if dia_diem:
                    cac_phan.append(f"Địa điểm: {', '.join(dia_diem)}")
            
            # People
            if "people" in entities:
                nguoi = entities["people"]
                if nguoi:
                    cac_phan.append(f"Người: {', '.join(nguoi)}")
            
            # Actions
            if "actions" in entities:
                hanh_dong = entities["actions"]
                if hanh_dong:
                    cac_phan.append(f"Hành động: {', '.join(hanh_dong)}")
        
        return "\n".join(cac_phan)
    
    async def trich_xuat_anh_tu_html(
        self,
        noi_dung_html: str,
        user_id: int,
        note_id: int
    ) -> Optional[str]:
        """
        Trích xuất ảnh từ HTML content (base64 hoặc URL)
        
        Returns:
            Tên file ảnh đã lưu hoặc None
        """
        try:
            soup = BeautifulSoup(noi_dung_html, 'html.parser')
            img_tags = soup.find_all('img')
            
            if not img_tags:
                return None
            
            # Lấy ảnh đầu tiên
            img = img_tags[0]
            src = img.get('src', '')
            
            # Xử lý base64 image
            if src.startswith('data:image'):
                return await self._luu_base64_image(src, user_id, note_id)
            
            # TODO: Xử lý URL image (download từ external source)
            
        except Exception as e:
            logger.error(f"Lỗi trích xuất ảnh từ HTML: {str(e)}")
        
        return None
    
    async def _luu_base64_image(
        self,
        base64_src: str,
        user_id: int,
        note_id: int
    ) -> str:
        """Lưu base64 image từ HTML"""
        # Parse base64
        # Format: data:image/png;base64,iVBORw0KG...
        match = re.match(r'data:image/(\w+);base64,(.+)', base64_src)
        if not match:
            raise ValueError("Invalid base64 image format")
        
        image_format = match.group(1)
        image_data = match.group(2)
        
        # Decode base64
        import io
        from PIL import Image
        
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        # Generate filename
        import uuid
        ten_file = f"{user_id}_{note_id}_{uuid.uuid4().hex}.{image_format}"
        
        # Save to storage
        upload_dir = Path(storage_service.base_path) / "images"
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        duong_dan = upload_dir / ten_file
        image.save(duong_dan)
        
        logger.info(f"Đã lưu base64 image: {ten_file}")
        return ten_file
    
    def lam_sach_html(self, noi_dung_html: str) -> str:
        """
        Loại bỏ HTML tags, chỉ giữ text thuần
        
        Args:
            noi_dung_html: HTML content
            
        Returns:
            Clean text
        """
        if not noi_dung_html:
            return ""
        
        try:
            soup = BeautifulSoup(noi_dung_html, 'html.parser')
            
            # Loại bỏ script và style tags
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Lấy text
            text = soup.get_text()
            
            # Làm sạch whitespace
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            return text
            
        except Exception as e:
            logger.error(f"Lỗi làm sạch HTML: {str(e)}")
            # Fallback: regex simple
            return re.sub(r'<[^>]+>', '', noi_dung_html)
    
    async def cap_nhat_note(
        self,
        db: AsyncSession,
        note: Note,
        tieu_de: Optional[str] = None,
        noi_dung: Optional[str] = None,
        is_pinned: Optional[bool] = None,
        is_archived: Optional[bool] = None,
        re_process: bool = False
    ) -> Note:
        """
        Cập nhật note
        
        Args:
            db: Database session
            note: Note object
            tieu_de: Tiêu đề mới (optional)
            noi_dung: Nội dung mới (optional)
            is_pinned: Pin status (optional)
            is_archived: Archive status (optional)
            re_process: Có xử lý lại AI/embedding không
            
        Returns:
            Note đã cập nhật
        """
        co_thay_doi_noi_dung = False
        
        if tieu_de is not None:
            note.title = tieu_de
            co_thay_doi_noi_dung = True
        
        if noi_dung is not None:
            note.content = noi_dung
            note.clean_text_content = self.lam_sach_html(noi_dung)
            co_thay_doi_noi_dung = True
        
        if is_pinned is not None:
            note.is_pinned = is_pinned
        
        if is_archived is not None:
            note.is_archived = is_archived
        
        # Re-process nếu cần
        if co_thay_doi_noi_dung and re_process:
            note.extraction_status = "pending"
            note.extracted_data = None
            note.embedding = None
        
        await db.commit()
        await db.refresh(note)
        
        return note
    
    async def xoa_note(
        self,
        db: AsyncSession,
        note: Note
    ):
        """
        Xóa note và cleanup images
        
        Args:
            db: Database session
            note: Note cần xóa
        """
        logger.info(f"Xóa note {note.id}")
        
        # Xóa ảnh nếu có
        if note.image_filename:
            try:
                await storage_service.delete_image(note.image_filename)
                logger.info(f"Đã xóa ảnh: {note.image_filename}")
            except Exception as e:
                logger.error(f"Lỗi xóa ảnh: {str(e)}")
        
        # Xóa note (cascade sẽ xóa relationships)
        await db.delete(note)
        await db.commit()
        
        logger.info(f"Đã xóa note {note.id}")


# Singleton instance
note_service = NoteService()
