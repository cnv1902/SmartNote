"""
WebSocket Manager cho real-time notifications
"""
from typing import Dict, List
from fastapi import WebSocket, WebSocketDisconnect
import json
import logging

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Quản lý WebSocket connections cho real-time notifications"""
    
    def __init__(self):
        # Dict: user_id -> list of WebSocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """Kết nối WebSocket cho user"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        
        self.active_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected via WebSocket (total connections: {len(self.active_connections[user_id])})")
    
    def disconnect(self, websocket: WebSocket, user_id: int):
        """Ngắt kết nối WebSocket"""
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            
            # Xóa user khỏi dict nếu không còn connections
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
            
            logger.info(f"User {user_id} disconnected from WebSocket")
    
    async def send_to_user(self, user_id: int, message: dict):
        """
        Gửi message tới tất cả connections của 1 user
        
        Args:
            user_id: ID của user
            message: Dict message sẽ được JSON.stringify
        """
        if user_id not in self.active_connections:
            logger.debug(f"User {user_id} không có active connections")
            return
        
        # Gửi tới tất cả connections của user
        dead_connections = []
        
        for connection in self.active_connections[user_id]:
            try:
                await connection.send_json(message)
                logger.debug(f"Sent message to user {user_id}: {message.get('type', 'unknown')}")
            except Exception as e:
                logger.error(f"Lỗi gửi message tới user {user_id}: {str(e)}")
                dead_connections.append(connection)
        
        # Cleanup dead connections
        for connection in dead_connections:
            self.disconnect(connection, user_id)
    
    async def broadcast(self, message: dict, exclude_user_id: int = None):
        """
        Broadcast message tới tất cả users (trừ exclude_user_id nếu có)
        
        Args:
            message: Dict message
            exclude_user_id: User ID cần loại trừ (optional)
        """
        for user_id in list(self.active_connections.keys()):
            if exclude_user_id and user_id == exclude_user_id:
                continue
            
            await self.send_to_user(user_id, message)
    
    def get_active_users(self) -> List[int]:
        """Lấy danh sách user IDs đang online"""
        return list(self.active_connections.keys())
    
    def get_connection_count(self, user_id: int = None) -> int:
        """
        Đếm số connections
        
        Args:
            user_id: Nếu có, đếm connections của user này. Nếu None, đếm tất cả.
        
        Returns:
            Số connections
        """
        if user_id:
            return len(self.active_connections.get(user_id, []))
        
        return sum(len(conns) for conns in self.active_connections.values())


# Global singleton instance
websocket_manager = WebSocketManager()
