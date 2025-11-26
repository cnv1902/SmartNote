"""
Storage Service - Abstraction cho local và cloud storage
"""
import os
import uuid
import aiofiles
from pathlib import Path
from typing import Optional
from fastapi import UploadFile

from app.config import settings


class StorageService:
    """Service quản lý lưu trữ file"""
    
    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE
        
        if self.storage_type == "local":
            self.base_path = Path(settings.UPLOAD_DIR)
            self.base_path.mkdir(parents=True, exist_ok=True)
        else:
            self.base_url = settings.BASE_URL
    
    async def save_image(
        self,
        file: UploadFile,
        user_id: int,
        subfolder: str = "images"
    ) -> str:
        """
        Lưu ảnh và trả về filename
        
        Args:
            file: File upload từ FastAPI
            user_id: ID người dùng
            subfolder: Thư mục con (images, thumbnails, etc.)
            
        Returns:
            Filename đã lưu (không bao gồm path)
            
        Raises:
            ValueError: Nếu file không phải ảnh
            IOError: Nếu lỗi khi lưu file
        """
        # Validate file type
        if not file.content_type or not file.content_type.startswith("image/"):
            raise ValueError(f"File phải là ảnh, nhận được: {file.content_type}")
        
        # Generate unique filename
        file_ext = self._get_file_extension(file.filename)
        filename = f"{user_id}_{uuid.uuid4().hex}{file_ext}"
        
        if self.storage_type == "local":
            return await self._save_local(file, filename, subfolder)
        else:
            return await self._save_cloud(file, filename, subfolder)
    
    async def _save_local(
        self,
        file: UploadFile,
        filename: str,
        subfolder: str
    ) -> str:
        """Lưu file vào local filesystem"""
        # Tạo thư mục user
        user_folder = self.base_path / subfolder
        user_folder.mkdir(parents=True, exist_ok=True)
        
        file_path = user_folder / filename
        
        # Đọc content - file.read() trả về bytes
        content = await file.read()
        if not isinstance(content, bytes):
            raise ValueError(f"File content phải là bytes, nhận được: {type(content)}")
        
        # Ghi file async
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)
        
        # Reset file pointer cho lần đọc tiếp theo (nếu cần)
        await file.seek(0)
        
        return filename
    
    async def _save_cloud(
        self,
        file: UploadFile,
        filename: str,
        subfolder: str
    ) -> str:
        """
        Upload file lên cloud storage (S3-compatible)
        TODO: Implement S3/CDN upload
        """
        raise NotImplementedError(
            "Cloud storage chưa được implement. "
            "Đặt STORAGE_TYPE=local trong .env"
        )
    
    def get_image_url(self, filename: Optional[str], subfolder: str = "images") -> Optional[str]:
        """
        Lấy URL truy cập ảnh
        
        Args:
            filename: Tên file
            subfolder: Thư mục con
            
        Returns:
            URL đầy đủ để truy cập ảnh
        """
        if not filename:
            return None
        
        if self.storage_type == "local":
            # Trả về relative URL, FastAPI sẽ serve static files
            return f"/uploads/{subfolder}/{filename}"
        else:
            # Cloud URL
            return f"{self.base_url}/{subfolder}/{filename}"
    
    async def delete_image(self, filename: str, subfolder: str = "images") -> bool:
        """
        Xóa ảnh
        
        Args:
            filename: Tên file cần xóa
            subfolder: Thư mục con
            
        Returns:
            True nếu xóa thành công, False nếu file không tồn tại
        """
        if self.storage_type == "local":
            file_path = self.base_path / subfolder / filename
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        else:
            # TODO: Implement cloud delete
            raise NotImplementedError("Cloud delete chưa được implement")
    
    def _get_file_extension(self, filename: Optional[str]) -> str:
        """Lấy extension từ filename"""
        if not filename:
            return ".jpg"
        
        ext = os.path.splitext(filename)[1].lower()
        # Validate extension
        allowed_exts = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
        return ext if ext in allowed_exts else ".jpg"
    
    def get_local_path(self, filename: str, subfolder: str = "images") -> Optional[Path]:
        """
        Lấy đường dẫn local file (chỉ cho local storage)
        
        Args:
            filename: Tên file
            subfolder: Thư mục con
            
        Returns:
            Path object hoặc None nếu không phải local storage
        """
        if self.storage_type != "local":
            return None
        
        return self.base_path / subfolder / filename


# Singleton instance
storage_service = StorageService()
