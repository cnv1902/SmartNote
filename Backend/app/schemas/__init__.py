"""
Pydantic schemas cho request/response
"""
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, EmailStr, Field, field_validator


# ============= USER SCHEMAS =============

class UserBase(BaseModel):
    """Base schema cho User"""
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)


class UserCreate(UserBase):
    """Schema cho đăng ký user mới"""
    password: str = Field(min_length=8, max_length=100)


class UserResponse(UserBase):
    """Schema cho response User"""
    id: int
    prefs: Dict[str, Any]
    created_utc: datetime
    last_active_utc: Optional[datetime] = None
    
    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    """Schema cho cập nhật User"""
    display_name: Optional[str] = Field(None, min_length=1, max_length=100)
    prefs: Optional[Dict[str, Any]] = None


# ============= AUTH SCHEMAS =============

class TokenResponse(BaseModel):
    """Schema cho JWT tokens"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    """Schema cho đăng nhập"""
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    """Schema cho refresh token"""
    refresh_token: str


# ============= TAG SCHEMAS =============

class TagBase(BaseModel):
    """Base schema cho Tag"""
    name: str = Field(min_length=1, max_length=30)
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$", default="#3366FF")


class TagCreate(TagBase):
    """Schema cho tạo Tag"""
    pass


class TagResponse(TagBase):
    """Schema cho response Tag"""
    id: int
    user_id: int
    created_utc: datetime
    
    model_config = {"from_attributes": True}


class TagUpdate(BaseModel):
    """Schema cho cập nhật Tag"""
    name: Optional[str] = Field(None, min_length=1, max_length=30)
    color: Optional[str] = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")


# ============= NOTE SCHEMAS =============

class NoteBase(BaseModel):
    """Base schema cho Note"""
    title: str = Field(min_length=1, max_length=250)
    content: str = Field(min_length=1)  # HTML content từ React Quill


class NoteCreate(NoteBase):
    """Schema cho tạo Note - có thể kèm ảnh"""
    # image_file sẽ được upload riêng qua multipart/form-data
    pass


class NoteUpdate(BaseModel):
    """Schema cho cập nhật Note"""
    title: Optional[str] = Field(None, min_length=1, max_length=250)
    content: Optional[str] = Field(None, min_length=1)
    is_pinned: Optional[bool] = None
    is_archived: Optional[bool] = None


class ExtractedEntity(BaseModel):
    """Schema cho entities được extract"""
    amounts: Optional[List[Dict[str, Any]]] = None
    dates: Optional[List[str]] = None
    times: Optional[List[str]] = None
    people: Optional[List[str]] = None
    locations: Optional[List[Dict[str, Any]]] = None
    actions: Optional[List[str]] = None


class ExtractedData(BaseModel):
    """Schema cho extracted_data"""
    categories: List[str] = []
    priority: Optional[str] = None
    auto_tags: List[str] = []
    entities: Optional[ExtractedEntity] = None
    reminder_suggestions: Optional[List[Dict[str, Any]]] = None
    data_quality: Optional[Dict[str, Any]] = None
    image_analysis_insights: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = None


class NoteResponse(NoteBase):
    """Schema cho response Note"""
    id: int
    user_id: int
    note_type: Literal["text", "image", "mixed"]
    image_filename: Optional[str] = None
    image_url: Optional[str] = None  # URL để truy cập ảnh
    
    # OCR & Metadata
    ocr_text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    image_metadata: Optional[Dict[str, Any]] = None
    
    # AI Processing
    extracted_data: Optional[ExtractedData] = None
    extraction_status: Literal["pending", "processing", "completed", "failed"]
    ai_model_version: Optional[str] = None
    
    # Metadata
    is_pinned: bool
    is_archived: bool
    created_utc: datetime
    updated_utc: datetime
    
    # Relations
    tags: List[TagResponse] = []
    
    model_config = {"from_attributes": True}


class NoteListResponse(BaseModel):
    """Schema cho danh sách Notes"""
    items: List[NoteResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


# ============= EVENT SCHEMAS =============

class EventBase(BaseModel):
    """Base schema cho Event"""
    event_type: Literal["reminder", "deadline", "follow_up"]
    event_utc: datetime


class EventCreate(EventBase):
    """Schema cho tạo Event"""
    note_id: int


class EventResponse(EventBase):
    """Schema cho response Event"""
    id: int
    note_id: int
    is_triggered: bool
    created_utc: datetime
    
    model_config = {"from_attributes": True}


class EventUpdate(BaseModel):
    """Schema cho cập nhật Event"""
    is_triggered: Optional[bool] = None
    event_utc: Optional[datetime] = None


# Aliases cho backward compatibility
NoteEventCreate = EventCreate
NoteEventUpdate = EventUpdate
NoteEventResponse = EventResponse


# ============= FINANCE SCHEMAS =============

class FinanceResponse(BaseModel):
    """Schema cho response Finance"""
    note_id: int
    amount: float
    currency: str
    category: str
    is_income: bool
    transaction_date: date
    created_utc: datetime
    
    model_config = {"from_attributes": True}


# Alias cho backward compatibility
NoteFinanceResponse = FinanceResponse


class FinanceSummary(BaseModel):
    """Schema cho tổng hợp tài chính"""
    total_income: float
    total_expense: float
    net_savings: float
    category_breakdown: Dict[str, float]
    transaction_count: int
    date_range: Dict[str, date]
    data_confidence: Optional[float] = None


class FinanceCategoryBreakdown(BaseModel):
    """Schema cho category breakdown"""
    category: str
    total_income: float
    total_expense: float
    net_amount: float
    transaction_count: int


# ============= CHAT SCHEMAS =============

class ChatRequest(BaseModel):
    """Schema cho chat request"""
    question: str = Field(min_length=1, description="Câu hỏi của user")
    session_id: Optional[int] = Field(None, description="ID của session (None = tạo mới)")
    max_context_notes: int = Field(default=5, ge=1, le=20, description="Số lượng notes làm context tối đa")


class ChatMessageCreate(BaseModel):
    """Schema cho tạo tin nhắn chat"""
    content: str = Field(min_length=1)
    session_id: Optional[int] = None  # Nếu None, tạo session mới


class ChatMessageResponse(BaseModel):
    """Schema cho response tin nhắn chat"""
    id: int
    session_id: int
    role: Literal["user", "assistant", "system"]
    content: str
    notes_used: Optional[List[Dict[str, Any]]] = None
    token_count: Optional[int] = None
    created_utc: datetime
    
    model_config = {"from_attributes": True}


class ChatSessionResponse(BaseModel):
    """Schema cho response phiên chat"""
    id: int
    user_id: int
    title: str
    created_utc: datetime
    updated_utc: datetime
    is_archived: bool
    messages: List[ChatMessageResponse] = []
    
    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    """Schema cho response chat API"""
    answer: str = Field(description="Câu trả lời từ AI")
    session_id: int = Field(description="ID của chat session")
    context_note_ids: List[int] = Field(default=[], description="IDs của notes được dùng làm context")
    question: str = Field(description="Câu hỏi gốc")


# ============= SEARCH SCHEMAS =============

class SearchFilters(BaseModel):
    """Schema cho search filters"""
    tags: Optional[List[int]] = None
    note_type: Optional[Literal["text", "image", "mixed"]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    has_location: Optional[bool] = None
    location_radius: Optional[Dict[str, float]] = None  # {lat, lon, radius_km}
    has_image: Optional[bool] = None
    categories: Optional[List[str]] = None


class SearchRequest(BaseModel):
    """Schema cho tìm kiếm"""
    query: str = Field(min_length=1, description="Query string")
    mode: Literal["hybrid", "vector", "fulltext", "metadata"] = Field(default="hybrid", description="Search mode")
    filters: Optional[SearchFilters] = Field(None, description="Additional filters")
    limit: int = Field(default=20, ge=1, le=100, description="Max results")
    offset: int = Field(default=0, ge=0, description="Offset for pagination")


class SearchResult(BaseModel):
    """Schema cho kết quả tìm kiếm"""
    note_id: int
    title: str
    content_snippet: str
    relevance_score: float
    match_type: str  # "vector", "fulltext", "hybrid", "metadata"
    created_utc: datetime
    note_type: str
    has_image: bool
    
    model_config = {"from_attributes": True}


class SearchResponse(BaseModel):
    """Schema cho response tìm kiếm"""
    results: List[SearchResult]
    total: int
    query: str
    mode: str
    limit: int
    offset: int


# ============= REPORT SCHEMAS =============

class ReportPeriod(BaseModel):
    """Schema cho period trong report"""
    from_: datetime = Field(alias="from")
    to: datetime
    type: Literal["weekly", "monthly", "custom"]
    
    model_config = {"populate_by_name": True}


class NoteStatistics(BaseModel):
    """Schema cho note statistics"""
    total_notes: int
    by_type: Dict[str, int]
    with_images: int
    with_ocr: int
    avg_notes_per_day: float


class FinancialSummary(BaseModel):
    """Schema cho financial summary"""
    total_income: float
    total_expense: float
    balance: float
    top_spending_categories: List[Dict[str, Any]]
    avg_daily_expense: float
    transaction_count: int


class EventsSummary(BaseModel):
    """Schema cho events summary"""
    total_events: int
    by_type: Dict[str, int]
    triggered: int
    overdue: int
    upcoming: int


class LocationCluster(BaseModel):
    """Schema cho location cluster"""
    latitude: float
    longitude: float
    visit_count: int
    notes: List[int]


class DataQualityMetrics(BaseModel):
    """Schema cho data quality metrics"""
    total_notes: int
    completeness_score: float
    notes_with_title: int
    notes_with_content: int
    notes_with_extracted_data: int
    notes_with_embedding: int


class ReportResponse(BaseModel):
    """Schema cho response report"""
    period: ReportPeriod
    statistics: NoteStatistics
    financial_summary: FinancialSummary
    events_summary: EventsSummary
    locations: List[LocationCluster]
    data_quality: DataQualityMetrics
    ai_insights: str


# ============= AI INSIGHT SCHEMAS =============

class AIInsightResponse(BaseModel):
    """Schema cho response AI Insight"""
    id: int
    user_id: int
    note_id: Optional[int]
    insight_type: Literal["finance", "reminder", "summary", "trend"]
    insight_data: Dict[str, Any]
    created_utc: datetime
    expiry_utc: Optional[datetime]
    
    model_config = {"from_attributes": True}


# ============= ERROR SCHEMAS =============

class ErrorResponse(BaseModel):
    """Schema cho error response"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


# ============= EXPORTS =============

__all__ = [
    # User
    "UserCreate", "UserResponse", "UserUpdate",
    # Auth
    "TokenResponse", "LoginRequest", "RefreshTokenRequest",
    # Tag
    "TagCreate", "TagResponse", "TagUpdate",
    # Note
    "NoteCreate", "NoteUpdate", "NoteResponse", "NoteListResponse",
    "ExtractedEntity", "ExtractedData",
    # Event
    "EventCreate", "EventResponse", "EventUpdate",
    "NoteEventCreate", "NoteEventUpdate", "NoteEventResponse",  # Aliases
    # Finance
    "FinanceResponse", "NoteFinanceResponse", "FinanceSummary", "FinanceCategoryBreakdown",
    # Chat
    "ChatMessageCreate", "ChatMessageResponse", "ChatSessionResponse",
    "ChatRequest", "ChatResponse",
    # Search
    "SearchFilters", "SearchRequest", "SearchResult", "SearchResponse",
    # Report
    "ReportPeriod", "NoteStatistics", "FinancialSummary", "EventsSummary",
    "LocationCluster", "DataQualityMetrics", "ReportResponse",
    # AI Insight
    "AIInsightResponse",
    # Error
    "ErrorResponse",
]
