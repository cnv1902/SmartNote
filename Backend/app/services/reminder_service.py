"""
Service xử lý tự động tạo và quản lý reminders từ extracted_data
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Reminder, Note
import logging

logger = logging.getLogger(__name__)


class ReminderService:
    """Service tạo và quản lý reminders tự động"""
    
    @staticmethod
    async def create_reminders_from_note(
        session: AsyncSession,
        note: Note,
        extracted_data: dict
    ) -> list[Reminder]:
        """
        Tự động tạo reminders từ extracted_data của note
        
        Args:
            session: SQLAlchemy async session
            note: Note object
            extracted_data: Dict chứa entities với meeting_date, meeting_time
            
        Returns:
            List các Reminder objects đã tạo
        """
        reminders = []
        
        # Kiểm tra xem có meeting_date và meeting_time không
        entities = extracted_data.get("entities", {})
        meeting_date = entities.get("meeting_date")
        meeting_time = entities.get("meeting_time")
        
        if not meeting_date or not meeting_time:
            logger.info(f"Note {note.id} không có meeting_date/time, bỏ qua tạo reminder")
            return reminders
        
        # Parse datetime
        try:
            event_datetime = ReminderService._parse_meeting_datetime(meeting_date, meeting_time)
            if not event_datetime:
                return reminders
            
            # Kiểm tra sự kiện đã qua chưa (so với giờ Hà Nội)
            from datetime import timezone, timedelta as td
            hanoi_tz = timezone(td(hours=7))
            now = datetime.now(hanoi_tz)
            if event_datetime <= now:
                logger.info(f"Sự kiện đã qua ({event_datetime}), không tạo reminder")
                return reminders
            
            # Lấy meeting topic để tạo message
            meeting_topic = entities.get("meeting_topic", {})
            topic_name = meeting_topic.get("name", note.title)
            
            # Tạo reminder trước 4 giờ
            reminder_4h = await ReminderService._create_before_hours_reminder(
                session, note, event_datetime, hours_before=4, topic=topic_name
            )
            if reminder_4h:
                reminders.append(reminder_4h)
            
            # Tạo reminder đúng giờ
            reminder_exact = await ReminderService._create_exact_time_reminder(
                session, note, event_datetime, topic=topic_name
            )
            if reminder_exact:
                reminders.append(reminder_exact)
            
            logger.info(f"Đã tạo {len(reminders)} reminders cho note {note.id}")
            
        except Exception as e:
            logger.error(f"Lỗi tạo reminders cho note {note.id}: {str(e)}")
        
        return reminders
    
    @staticmethod
    def _parse_meeting_datetime(meeting_date: dict, meeting_time: dict) -> Optional[datetime]:
        """
        Parse meeting_date và meeting_time thành datetime object với timezone Hà Nội (UTC+7)
        
        Args:
            meeting_date: {"date": "2024-01-21", ...}
            meeting_time: {"time": "20:00", ...}
            
        Returns:
            datetime object với timezone UTC+7 hoặc None nếu parse fail
        """
        try:
            date_str = meeting_date.get("date")
            time_str = meeting_time.get("time")
            
            if not date_str or not time_str:
                return None
            
            # Parse: "2024-01-21" + "20:00" -> datetime
            datetime_str = f"{date_str} {time_str}"
            event_datetime = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
            
            # Set timezone Hà Nội (UTC+7)
            from datetime import timezone, timedelta as td
            hanoi_tz = timezone(td(hours=7))
            event_datetime = event_datetime.replace(tzinfo=hanoi_tz)
            
            return event_datetime
            
        except Exception as e:
            logger.error(f"Lỗi parse meeting datetime: {str(e)}")
            return None
    
    @staticmethod
    async def _create_before_hours_reminder(
        session: AsyncSession,
        note: Note,
        event_datetime: datetime,
        hours_before: int,
        topic: str
    ) -> Optional[Reminder]:
        """Tạo reminder nhắc trước X giờ"""
        reminder_time = event_datetime - timedelta(hours=hours_before)
        
        # Kiểm tra reminder_time đã qua chưa (dùng UTC+7)
        from datetime import timezone, timedelta as td
        hanoi_tz = timezone(td(hours=7))
        now = datetime.now(hanoi_tz)
        if reminder_time <= now:
            logger.info(f"Reminder time trước {hours_before}h đã qua, bỏ qua")
            return None
        
        message = f"⏰ Nhắc nhở: '{topic}' sẽ diễn ra sau {hours_before} giờ nữa ({event_datetime.strftime('%H:%M')})"
        
        reminder = Reminder(
            note_id=note.id,
            user_id=note.user_id,
            reminder_time=reminder_time,
            notification_type="before_hours",
            hours_before=hours_before,
            message=message,
            original_event_time=event_datetime,
            status="pending",
            is_sent=False
        )
        
        session.add(reminder)
        return reminder
    
    @staticmethod
    async def _create_exact_time_reminder(
        session: AsyncSession,
        note: Note,
        event_datetime: datetime,
        topic: str
    ) -> Optional[Reminder]:
        """Tạo reminder nhắc đúng giờ"""
        from datetime import timezone, timedelta
        hanoi_tz = timezone(timedelta(hours=7))
        now = datetime.now(hanoi_tz)
        if event_datetime <= now:
            return None
        
        message = f"🔔 Đã đến giờ: '{topic}' bắt đầu ngay bây giờ!"
        
        reminder = Reminder(
            note_id=note.id,
            user_id=note.user_id,
            reminder_time=event_datetime,
            notification_type="exact_time",
            hours_before=None,
            message=message,
            original_event_time=event_datetime,
            status="pending",
            is_sent=False
        )
        
        session.add(reminder)
        return reminder
    
    @staticmethod
    async def get_pending_reminders(session: AsyncSession) -> list[Reminder]:
        """
        Lấy tất cả reminders cần gửi (pending và đã đến giờ)
        
        Returns:
            List các Reminder objects
        """
        from datetime import timezone, timedelta
        hanoi_tz = timezone(timedelta(hours=7))
        now = datetime.now(hanoi_tz)
        result = await session.execute(
            select(Reminder)
            .where(Reminder.status == "pending")
            .where(Reminder.is_sent == False)
            .where(Reminder.reminder_time <= now)
            .order_by(Reminder.reminder_time)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def mark_reminder_as_sent(session: AsyncSession, reminder: Reminder):
        """Đánh dấu reminder đã gửi"""
        from datetime import timezone, timedelta
        hanoi_tz = timezone(timedelta(hours=7))
        reminder.status = "sent"
        reminder.is_sent = True
        reminder.sent_at = datetime.now(hanoi_tz)
        await session.commit()
    
    @staticmethod
    async def snooze_reminder(
        session: AsyncSession,
        reminder_id: int,
        snooze_minutes: int = 10
    ) -> Optional[Reminder]:
        """
        Snooze reminder (hoãn lại)
        
        Args:
            reminder_id: ID của reminder
            snooze_minutes: Số phút hoãn lại
            
        Returns:
            Reminder object đã cập nhật
        """
        result = await session.execute(
            select(Reminder).where(Reminder.id == reminder_id)
        )
        reminder = result.scalar_one_or_none()
        
        if not reminder:
            return None
        
        from datetime import timezone, timedelta
        hanoi_tz = timezone(timedelta(hours=7))
        new_reminder_time = datetime.now(hanoi_tz) + timedelta(minutes=snooze_minutes)
        reminder.reminder_time = new_reminder_time
        reminder.status = "snoozed"
        reminder.snooze_until = new_reminder_time
        
        await session.commit()
        return reminder
    
    @staticmethod
    async def cancel_reminder(session: AsyncSession, reminder_id: int) -> bool:
        """Hủy reminder"""
        result = await session.execute(
            select(Reminder).where(Reminder.id == reminder_id)
        )
        reminder = result.scalar_one_or_none()
        
        if not reminder:
            return False
        
        reminder.status = "cancelled"
        await session.commit()
        return True
    
    @staticmethod
    async def get_user_reminders(
        session: AsyncSession,
        user_id: int,
        status: Optional[str] = None
    ) -> list[Reminder]:
        """
        Lấy danh sách reminders của user
        
        Args:
            user_id: ID của user
            status: Filter theo status (optional)
            
        Returns:
            List các Reminder objects
        """
        query = select(Reminder).where(Reminder.user_id == user_id)
        
        if status:
            query = query.where(Reminder.status == status)
        
        query = query.order_by(Reminder.reminder_time.desc())
        
        result = await session.execute(query)
        return list(result.scalars().all())
