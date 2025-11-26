"""
Report Service - Generate báo cáo định kỳ với AI insights
"""
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from collections import defaultdict
import logging

from app.models import Note, NoteFinance, NoteEvent, User
from app.services.ai_client import AIClientFactory
from app.utils.prompts import ENHANCED_REPORT_PROMPT
from app.config import settings


logger = logging.getLogger(__name__)


class ReportService:
    """Service tạo báo cáo định kỳ với AI analysis"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.chat_client = AIClientFactory.create_chat_client()
    
    async def tao_bao_cao_tuan(
        self,
        user_id: int,
        tu_ngay: Optional[datetime] = None,
        den_ngay: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Tạo báo cáo tuần
        
        Args:
            user_id: ID của user
            tu_ngay: Ngày bắt đầu (default: 7 ngày trước)
            den_ngay: Ngày kết thúc (default: hôm nay)
        
        Returns:
            Dict chứa báo cáo với:
            - period: {from, to}
            - statistics: Note stats
            - financial_summary: Tài chính
            - events_summary: Sự kiện
            - locations: Địa điểm thường xuyên
            - ai_insights: Phân tích từ LLM
        """
        # Default: 7 ngày qua
        if not den_ngay:
            den_ngay = datetime.utcnow()
        
        if not tu_ngay:
            tu_ngay = den_ngay - timedelta(days=7)
        
        logger.info(f"Tạo báo cáo tuần cho user {user_id} từ {tu_ngay} đến {den_ngay}")
        
        # 1. Note statistics
        note_stats = await self._tinh_toan_note_stats(user_id, tu_ngay, den_ngay)
        
        # 2. Financial summary
        tai_chinh = await self._tinh_toan_tai_chinh(user_id, tu_ngay, den_ngay)
        
        # 3. Events summary
        su_kien = await self._tinh_toan_su_kien(user_id, tu_ngay, den_ngay)
        
        # 4. Location clustering
        dia_diem = await self._phan_tich_dia_diem(user_id, tu_ngay, den_ngay)
        
        # 5. Data quality metrics
        chat_luong = await self._danh_gia_chat_luong(user_id, tu_ngay, den_ngay)
        
        # 6. Generate AI insights
        ai_insights = await self._tao_ai_insights(
            user_id, tu_ngay, den_ngay,
            note_stats, tai_chinh, su_kien, dia_diem, chat_luong
        )
        
        bao_cao = {
            "period": {
                "from": tu_ngay.isoformat(),
                "to": den_ngay.isoformat(),
                "type": "weekly"
            },
            "statistics": note_stats,
            "financial_summary": tai_chinh,
            "events_summary": su_kien,
            "locations": dia_diem,
            "data_quality": chat_luong,
            "ai_insights": ai_insights,
            "generated_at": datetime.utcnow().isoformat()
        }
        
        logger.info("Đã tạo báo cáo tuần thành công")
        return bao_cao
    
    async def tao_bao_cao_thang(
        self,
        user_id: int,
        thang: Optional[int] = None,
        nam: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Tạo báo cáo tháng
        
        Args:
            user_id: ID của user
            thang: Tháng (1-12, default: tháng hiện tại)
            nam: Năm (default: năm hiện tại)
        
        Returns:
            Dict báo cáo tháng (tương tự báo cáo tuần nhưng period = "monthly")
        """
        now = datetime.utcnow()
        
        if not thang:
            thang = now.month
        
        if not nam:
            nam = now.year
        
        # Calculate date range
        tu_ngay = datetime(nam, thang, 1)
        
        if thang == 12:
            den_ngay = datetime(nam + 1, 1, 1) - timedelta(seconds=1)
        else:
            den_ngay = datetime(nam, thang + 1, 1) - timedelta(seconds=1)
        
        logger.info(f"Tạo báo cáo tháng {thang}/{nam} cho user {user_id}")
        
        # Reuse weekly report logic
        bao_cao = await self.tao_bao_cao_tuan(user_id, tu_ngay, den_ngay)
        bao_cao["period"]["type"] = "monthly"
        bao_cao["period"]["month"] = thang
        bao_cao["period"]["year"] = nam
        
        return bao_cao
    
    # ==================== PRIVATE METHODS ====================
    
    async def _tinh_toan_note_stats(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime
    ) -> Dict[str, Any]:
        """Thống kê notes"""
        # Count by note_type
        query = select(
            Note.note_type,
            func.count(Note.id).label("count")
        ).where(
            and_(
                Note.user_id == user_id,
                Note.created_at >= tu_ngay,
                Note.created_at <= den_ngay
            )
        ).group_by(Note.note_type)
        
        result = await self.db.execute(query)
        rows = result.all()
        
        loai_note = {row.note_type: row.count for row in rows}
        tong_notes = sum(loai_note.values())
        
        # Count with images
        query_images = select(func.count(Note.id)).where(
            and_(
                Note.user_id == user_id,
                Note.created_at >= tu_ngay,
                Note.created_at <= den_ngay,
                Note.image_url.isnot(None)
            )
        )
        co_anh = (await self.db.execute(query_images)).scalar() or 0
        
        # Count with OCR
        query_ocr = select(func.count(Note.id)).where(
            and_(
                Note.user_id == user_id,
                Note.created_at >= tu_ngay,
                Note.created_at <= den_ngay,
                Note.ocr_text.isnot(None)
            )
        )
        co_ocr = (await self.db.execute(query_ocr)).scalar() or 0
        
        return {
            "total_notes": tong_notes,
            "by_type": loai_note,
            "with_images": co_anh,
            "with_ocr": co_ocr,
            "avg_notes_per_day": round(tong_notes / 7 if tong_notes > 0 else 0, 2)
        }
    
    async def _tinh_toan_tai_chinh(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime
    ) -> Dict[str, Any]:
        """Tổng hợp tài chính"""
        query = select(NoteFinance).join(Note).where(
            and_(
                Note.user_id == user_id,
                NoteFinance.transaction_date >= tu_ngay,
                NoteFinance.transaction_date <= den_ngay
            )
        )
        
        result = await self.db.execute(query)
        transactions = result.scalars().all()
        
        tong_thu = sum(t.amount for t in transactions if t.transaction_type == "thu_nhap")
        tong_chi = sum(t.amount for t in transactions if t.transaction_type == "chi_tieu")
        
        # Category breakdown
        danh_muc_chi = defaultdict(float)
        danh_muc_thu = defaultdict(float)
        
        for t in transactions:
            category = t.category or "Khác"
            if t.transaction_type == "chi_tieu":
                danh_muc_chi[category] += t.amount
            elif t.transaction_type == "thu_nhap":
                danh_muc_thu[category] += t.amount
        
        # Top spending categories
        top_chi = sorted(danh_muc_chi.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_income": tong_thu,
            "total_expense": tong_chi,
            "balance": tong_thu - tong_chi,
            "transaction_count": len(transactions),
            "top_spending_categories": [
                {"category": cat, "amount": amt} for cat, amt in top_chi
            ],
            "avg_daily_expense": round(tong_chi / 7, 2) if tong_chi > 0 else 0
        }
    
    async def _tinh_toan_su_kien(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime
    ) -> Dict[str, Any]:
        """Tổng hợp sự kiện"""
        query = select(NoteEvent).join(Note).where(
            and_(
                Note.user_id == user_id,
                NoteEvent.event_time >= tu_ngay,
                NoteEvent.event_time <= den_ngay
            )
        )
        
        result = await self.db.execute(query)
        events = result.scalars().all()
        
        # Count by type
        loai_event = defaultdict(int)
        da_kich_hoat = 0
        qua_han = 0
        
        now = datetime.utcnow()
        
        for e in events:
            loai_event[e.event_type] += 1
            if e.is_triggered:
                da_kich_hoat += 1
            elif e.event_time < now:
                qua_han += 1
        
        return {
            "total_events": len(events),
            "by_type": dict(loai_event),
            "triggered": da_kich_hoat,
            "overdue": qua_han,
            "upcoming": len(events) - da_kich_hoat - qua_han
        }
    
    async def _phan_tich_dia_diem(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime
    ) -> List[Dict[str, Any]]:
        """Phân tích địa điểm thường xuyên"""
        query = select(Note).where(
            and_(
                Note.user_id == user_id,
                Note.created_at >= tu_ngay,
                Note.created_at <= den_ngay,
                Note.gps_latitude.isnot(None),
                Note.gps_longitude.isnot(None)
            )
        )
        
        result = await self.db.execute(query)
        notes = result.scalars().all()
        
        # Simple location clustering (group by rounded coordinates)
        dia_diem_dict = defaultdict(lambda: {"count": 0, "notes": []})
        
        for note in notes:
            # Round to 3 decimal places (~100m accuracy)
            lat_round = round(note.gps_latitude, 3)
            lon_round = round(note.gps_longitude, 3)
            key = f"{lat_round},{lon_round}"
            
            dia_diem_dict[key]["count"] += 1
            dia_diem_dict[key]["notes"].append(note.id)
            dia_diem_dict[key]["lat"] = note.gps_latitude
            dia_diem_dict[key]["lon"] = note.gps_longitude
        
        # Sort by frequency
        dia_diem_list = [
            {
                "latitude": data["lat"],
                "longitude": data["lon"],
                "visit_count": data["count"],
                "note_ids": data["notes"]
            }
            for key, data in dia_diem_dict.items()
        ]
        
        dia_diem_list.sort(key=lambda x: x["visit_count"], reverse=True)
        
        return dia_diem_list[:10]  # Top 10 locations
    
    async def _danh_gia_chat_luong(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime
    ) -> Dict[str, Any]:
        """Đánh giá chất lượng data"""
        query = select(Note).where(
            and_(
                Note.user_id == user_id,
                Note.created_at >= tu_ngay,
                Note.created_at <= den_ngay
            )
        )
        
        result = await self.db.execute(query)
        notes = result.scalars().all()
        
        if not notes:
            return {
                "total_notes": 0,
                "completeness_score": 0,
                "notes_with_title": 0,
                "notes_with_content": 0,
                "notes_with_extracted_data": 0,
                "notes_with_embedding": 0
            }
        
        co_tieu_de = sum(1 for n in notes if n.title and len(n.title) > 0)
        co_noi_dung = sum(1 for n in notes if n.content and len(n.content) > 10)
        co_extracted = sum(1 for n in notes if n.extracted_data)
        co_embedding = sum(1 for n in notes if n.embedding is not None)
        
        # Completeness score (0-100)
        diem = (
            (co_tieu_de / len(notes)) * 25 +
            (co_noi_dung / len(notes)) * 25 +
            (co_extracted / len(notes)) * 25 +
            (co_embedding / len(notes)) * 25
        )
        
        return {
            "total_notes": len(notes),
            "completeness_score": round(diem, 2),
            "notes_with_title": co_tieu_de,
            "notes_with_content": co_noi_dung,
            "notes_with_extracted_data": co_extracted,
            "notes_with_embedding": co_embedding
        }
    
    async def _tao_ai_insights(
        self,
        user_id: int,
        tu_ngay: datetime,
        den_ngay: datetime,
        note_stats: Dict,
        tai_chinh: Dict,
        su_kien: Dict,
        dia_diem: List,
        chat_luong: Dict
    ) -> str:
        """Tạo AI insights từ data"""
        # Build context cho LLM
        context = f"""
**THỐNG KÊ NOTES:**
- Tổng notes: {note_stats['total_notes']}
- Phân loại: {note_stats['by_type']}
- Có ảnh: {note_stats['with_images']}
- Có OCR: {note_stats['with_ocr']}
- Trung bình mỗi ngày: {note_stats['avg_notes_per_day']}

**TÀI CHÍNH:**
- Tổng thu: {tai_chinh['total_income']:,.0f} VND
- Tổng chi: {tai_chinh['total_expense']:,.0f} VND
- Số dư: {tai_chinh['balance']:,.0f} VND
- Số giao dịch: {tai_chinh['transaction_count']}
- Chi tiêu trung bình mỗi ngày: {tai_chinh['avg_daily_expense']:,.0f} VND
- Top danh mục chi tiêu: {tai_chinh['top_spending_categories']}

**SỰ KIỆN:**
- Tổng events: {su_kien['total_events']}
- Phân loại: {su_kien['by_type']}
- Đã kích hoạt: {su_kien['triggered']}
- Quá hạn: {su_kien['overdue']}
- Sắp tới: {su_kien['upcoming']}

**ĐỊA ĐIỂM:**
- Số địa điểm: {len(dia_diem)}
- Top locations: {dia_diem[:3] if dia_diem else 'Không có'}

**CHẤT LƯỢNG DATA:**
- Điểm hoàn thiện: {chat_luong['completeness_score']}/100
- Notes có title: {chat_luong['notes_with_title']}/{chat_luong['total_notes']}
- Notes có extracted data: {chat_luong['notes_with_extracted_data']}/{chat_luong['total_notes']}
"""
        
        # Build prompt
        prompt = f"""{ENHANCED_REPORT_PROMPT}

**KỲ BÁO CÁO:** {tu_ngay.strftime("%d/%m/%Y")} - {den_ngay.strftime("%d/%m/%Y")}

{context}

**YÊU CẦU:**
Viết báo cáo phân tích bằng Tiếng Việt với:
1. Tổng quan hoạt động (2-3 câu)
2. Phân tích tài chính (xu hướng chi tiêu, đề xuất)
3. Quản lý thời gian (events, deadlines)
4. Insights từ locations (nếu có)
5. Đánh giá data quality và đề xuất cải thiện
6. Khuyến nghị hành động cụ thể

Giữ báo cáo ngắn gọn (~200-300 từ), thân thiện và hữu ích.
"""
        
        try:
            insights = await self.chat_client.chat_completion(prompt, temperature=0.7)
        except Exception as e:
            logger.error(f"Lỗi khi tạo AI insights: {e}")
            insights = "Không thể tạo phân tích AI do lỗi kết nối."
        
        return insights
