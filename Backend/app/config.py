"""
Cấu hình ứng dụng - Load từ .env và validate
"""
from typing import Literal, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Cấu hình chính của ứng dụng"""
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False
    )
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://user:pass@localhost:5432/smartnote",
        description="Chuỗi kết nối PostgreSQL"
    )
    
    # Storage
    STORAGE_TYPE: Literal["local", "url"] = Field(
        default="local",
        description="Loại lưu trữ: local hoặc url (cloud)"
    )
    UPLOAD_DIR: str = Field(
        default="./uploads",
        description="Thư mục lưu file local"
    )
    BASE_URL: Optional[str] = Field(
        default=None,
        description="URL gốc cho cloud storage (S3, CDN)"
    )
    
    # AI Models Configuration
    API_EXTRACT_NAME: Literal[
        "LOCAL", "GPT", "GEMINI", "GROCK", "DEEPSEEK", "CLAUDE", "GOOGLE_CLOUD_VERSION"
    ] = Field(
        default="LOCAL",
        description="API dùng cho extraction"
    )
    API_CHAT_NAME: Literal[
        "LOCAL", "GPT", "GEMINI", "GROCK", "DEEPSEEK", "CLAUDE", "GOOGLE_CLOUD_VERSION"
    ] = Field(
        default="LOCAL",
        description="API dùng cho chat"
    )
    API_EXTRACT_EMBEDDING_NAME: Literal[
        "LOCAL", "GPT", "GEMINI", "GROCK", "DEEPSEEK", "CLAUDE", "GOOGLE_CLOUD_VERSION"
    ] = Field(
        default="GPT",
        description="API dùng cho embeddings"
    )
    
    # Model Names
    MODEL_EXTRACT: str = Field(
        default="gpt-4-vision-preview",
        description="Tên model cho extraction"
    )
    MODEL_CHAT: str = Field(
        default="gpt-4",
        description="Tên model cho chat"
    )
    MODEL_EXTRACT_EMBEDDING: str = Field(
        default="text-embedding-ada-002",
        description="Tên model cho embeddings"
    )
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    GROCK_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GOOGLE_CLOUD_VERSION: Optional[str] = None
    
    # JWT Settings
    JWT_SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key cho JWT"
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        description="Thuật toán JWT"
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Thời gian hết hạn access token (phút)"
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="Thời gian hết hạn refresh token (ngày)"
    )
    
    # OCR Settings
    TESSERACT_CMD: Optional[str] = Field(
        default=None,
        description="Đường dẫn đến tesseract (nếu cần)"
    )
    OCR_LANGUAGES: str = Field(
        default="vie+eng",
        description="Ngôn ngữ OCR (vie+eng cho tiếng Việt)"
    )
    
    # App Settings
    APP_NAME: str = "SmartNote API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Redis (cho cache và rate limiting)
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="URL kết nối Redis"
    )
    
    # Sentry (monitoring)
    SENTRY_DSN: Optional[str] = Field(
        default=None,
        description="Sentry DSN cho error tracking"
    )
    
    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate và convert database URL - PostgreSQL ONLY"""
        if not v:
            raise ValueError("DATABASE_URL is required")
        
        # Reject SQLite explicitly
        if v.startswith("sqlite"):
            raise ValueError(
                "❌ SQLite is NOT supported!\n"
                "SmartNote requires PostgreSQL 15+ with pgvector extension.\n"
                "Reason: Project uses JSONB, VECTOR, full-text search (GIN/GiST indexes).\n"
                "Example: postgresql+asyncpg://user:pass@localhost:5432/smartnote"
            )
        
        # Convert standard postgresql:// to asyncpg driver
        if v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif v.startswith("postgresql+asyncpg://"):
            return v
        else:
            raise ValueError(
                f"Invalid DATABASE_URL format: {v}\n"
                "Must start with 'postgresql://' or 'postgresql+asyncpg://'"
            )
    
    @field_validator("STORAGE_TYPE")
    @classmethod
    def validate_storage_config(cls, v: str, values) -> str:
        """Validate storage configuration"""
        if v == "url" and not values.data.get("BASE_URL"):
            raise ValueError("BASE_URL bắt buộc khi STORAGE_TYPE=url")
        return v
    
    def validate_api_key(self, api_name: str) -> str:
        """
        Validate và lấy API key cho provider cụ thể
        
        Args:
            api_name: Tên API provider
            
        Returns:
            API key string
            
        Raises:
            ValueError: Nếu API key không được cấu hình
        """
        key_mapping = {
            "GPT": self.OPENAI_API_KEY,
            "GEMINI": self.GEMINI_API_KEY,
            "GROCK": self.GROCK_API_KEY,
            "DEEPSEEK": self.DEEPSEEK_API_KEY,
            "CLAUDE": self.ANTHROPIC_API_KEY,
            "GOOGLE_CLOUD_VERSION": self.GOOGLE_CLOUD_VERSION,
        }
        
        if api_name == "LOCAL":
            return "localhost"  # Không cần key cho local
        
        api_key = key_mapping.get(api_name)
        if not api_key:
            raise ValueError(
                f"API key cho {api_name} chưa được cấu hình. "
                f"Vui lòng thêm {api_name}_API_KEY vào file .env"
            )
        return api_key
    
    def get_extraction_api_key(self) -> str:
        """Lấy API key cho extraction service"""
        return self.validate_api_key(self.API_EXTRACT_NAME)
    
    def get_chat_api_key(self) -> str:
        """Lấy API key cho chat service"""
        return self.validate_api_key(self.API_CHAT_NAME)
    
    def get_embedding_api_key(self) -> str:
        """Lấy API key cho embedding service"""
        return self.validate_api_key(self.API_EXTRACT_EMBEDDING_NAME)


# Singleton instance
settings = Settings()


# Validate cấu hình khi khởi động
def validate_startup_config():
    """
    Validate cấu hình khi ứng dụng khởi động
    Raise exception nếu có lỗi critical
    """
    errors = []
    
    # Kiểm tra database
    if not settings.DATABASE_URL:
        errors.append("DATABASE_URL không được cấu hình")
    
    # Kiểm tra API keys dựa trên config
    try:
        settings.get_extraction_api_key()
    except ValueError as e:
        errors.append(f"Extraction API: {str(e)}")
    
    try:
        settings.get_chat_api_key()
    except ValueError as e:
        errors.append(f"Chat API: {str(e)}")
    
    try:
        settings.get_embedding_api_key()
    except ValueError as e:
        errors.append(f"Embedding API: {str(e)}")
    
    # Kiểm tra storage
    if settings.STORAGE_TYPE == "url" and not settings.BASE_URL:
        errors.append("BASE_URL bắt buộc khi STORAGE_TYPE=url")
    
    if errors:
        error_msg = "\n".join([f"  - {err}" for err in errors])
        raise RuntimeError(
            f"Lỗi cấu hình ứng dụng:\n{error_msg}\n\n"
            "Vui lòng kiểm tra file .env và đảm bảo tất cả các biến cần thiết đã được cấu hình đúng."
        )
    
    print("✓ Cấu hình ứng dụng hợp lệ")
    print(f"  - Database: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else 'local'}")
    print(f"  - Storage: {settings.STORAGE_TYPE}")
    print(f"  - AI Extract: {settings.API_EXTRACT_NAME} ({settings.MODEL_EXTRACT})")
    print(f"  - AI Chat: {settings.API_CHAT_NAME} ({settings.MODEL_CHAT})")
    print(f"  - AI Embedding: {settings.API_EXTRACT_EMBEDDING_NAME} ({settings.MODEL_EXTRACT_EMBEDDING})")
