"""
WebSocket endpoint cho real-time notifications
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from app.services.websocket_manager import websocket_manager
from app.utils.auth import get_current_user_from_token
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token")
):
    """
    WebSocket endpoint cho real-time notifications
    
    Usage (JavaScript):
    ```js
    const ws = new WebSocket(`ws://localhost:8000/api/notifications/ws?token=${accessToken}`);
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('Notification:', data);
        
        if (data.type === 'reminder') {
            // Show reminder notification
            showNotification(data.message);
        }
    };
    ```
    
    Message format:
    ```json
    {
        "type": "reminder",
        "reminder_id": 123,
        "note_id": 456,
        "message": "⏰ Nhắc nhở: 'Họp đồ án' sẽ diễn ra sau 4 giờ nữa",
        "notification_type": "before_hours",
        "timestamp": "2024-01-20T14:00:00Z"
    }
    ```
    """
    try:
        # Authenticate user từ token
        user = await get_current_user_from_token(token)
        
        # Connect WebSocket
        await websocket_manager.connect(websocket, user.id)
        
        try:
            # Keep connection alive và listen for messages
            while True:
                # Receive message từ client (ping/pong, heartbeat, etc.)
                data = await websocket.receive_text()
                logger.debug(f"Received from user {user.id}: {data}")
                
                # Optional: Handle client messages (ping/pong)
                if data == "ping":
                    await websocket.send_text("pong")
        
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for user {user.id}")
        
        finally:
            websocket_manager.disconnect(websocket, user.id)
    
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        try:
            await websocket.close(code=1008, reason=str(e))
        except:
            pass
