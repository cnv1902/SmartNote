"""
Background scheduler để kiểm tra và gửi reminders
Sử dụng APScheduler để chạy định kỳ mỗi phút
"""
import asyncio
import logging
from datetime import datetime
from typing import List

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker as AsyncSessionLocal
from app.models import Reminder
from app.services.reminder_service import ReminderService

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler()


class ReminderScheduler:
    """Scheduler để kiểm tra và gửi reminders định kỳ"""
    
    @staticmethod
    async def check_and_send_reminders():
        """
        Kiểm tra reminders cần gửi và xử lý
        Chạy mỗi phút bởi APScheduler
        """
        logger.info("Đang kiểm tra pending reminders...")
        
        async with AsyncSessionLocal() as session:
            try:
                # Lấy tất cả reminders cần gửi
                pending_reminders = await ReminderService.get_pending_reminders(session)
                
                if not pending_reminders:
                    logger.debug("Không có reminder nào cần gửi")
                    return
                
                logger.info(f"Tìm thấy {len(pending_reminders)} reminders cần gửi")
                
                # Xử lý từng reminder
                for reminder in pending_reminders:
                    try:
                        # Gửi notification (WebSocket, email, push, etc.)
                        await ReminderScheduler._send_notification(reminder)
                        
                        # Đánh dấu đã gửi
                        await ReminderService.mark_reminder_as_sent(session, reminder)
                        
                        logger.info(f"Đã gửi reminder #{reminder.id}: {reminder.message}")
                        
                    except Exception as e:
                        logger.error(f"Lỗi gửi reminder #{reminder.id}: {str(e)}", exc_info=True)
                        # Tiếp tục với reminders khác
                
            except Exception as e:
                logger.error(f"Lỗi trong check_and_send_reminders: {str(e)}", exc_info=True)
    
    @staticmethod
    async def _send_notification(reminder: Reminder):
        """
        Gửi notification cho reminder qua WebSocket
        
        Args:
            reminder: Reminder object cần gửi
        """
        logger.info(f"Gửi notification cho reminder #{reminder.id}")
        
        from app.services.websocket_manager import websocket_manager
        
        # Tạo notification payload
        notification_data = {
            "type": "reminder",
            "reminder_id": reminder.id,
            "note_id": reminder.note_id,
            "message": reminder.message,
            "notification_type": reminder.notification_type,
            "hours_before": reminder.hours_before,
            "original_event_time": reminder.original_event_time.isoformat() if reminder.original_event_time else None,
            "timestamp": datetime.now().isoformat()
        }
        
        # Gửi qua WebSocket tới user
        try:
            await websocket_manager.send_to_user(reminder.user_id, notification_data)
            logger.info(f"✅ Đã gửi WebSocket notification tới user {reminder.user_id}")
        except Exception as ws_err:
            logger.error(f"Lỗi gửi WebSocket notification: {str(ws_err)}")
        
        # TODO: Tích hợp thêm channels khác nếu cần
        # await email_service.send_reminder_email(reminder)
        # await push_service.send_push_notification(reminder)
    
    @staticmethod
    def start():
        """Khởi động scheduler"""
        if scheduler.running:
            logger.warning("Scheduler đã chạy rồi")
            return
        
        # Thêm job: chạy mỗi phút
        scheduler.add_job(
            ReminderScheduler.check_and_send_reminders,
            trigger=IntervalTrigger(minutes=1),
            id="check_reminders",
            name="Check and send pending reminders",
            replace_existing=True,
            max_instances=1  # Đảm bảo chỉ 1 instance chạy cùng lúc
        )
        
        scheduler.start()
        logger.info("✅ Reminder Scheduler đã khởi động (interval: 1 phút)")
    
    @staticmethod
    def stop():
        """Dừng scheduler"""
        if not scheduler.running:
            return
        
        scheduler.shutdown(wait=True)
        logger.info("Reminder Scheduler đã dừng")


# Export singleton instance
reminder_scheduler = ReminderScheduler()
