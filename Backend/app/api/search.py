"""
Search API Endpoints - Tìm kiếm notes
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.database import get_db
from app.models import User
from app.schemas import SearchRequest, SearchResponse, SearchResult, ErrorResponse
from app.utils.auth import get_current_user
from app.services.search_service import SearchService


router = APIRouter()


@router.post(
    "",
    response_model=SearchResponse,
    responses={400: {"model": ErrorResponse}}
)
async def tim_kiem_notes(
    search_request: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tìm kiếm notes với hybrid search
    
    - **query**: Query string (required)
    - **mode**: Chế độ tìm kiếm (hybrid/vector/fulltext/metadata) - default: hybrid
    - **filters**: Filters bổ sung (optional):
        - tags: List[str]
        - note_type: str (text, image, voice, receipt, document)
        - date_from: datetime
        - date_to: datetime
        - has_location: bool
        - location_radius: {lat, lon, radius_km}
        - has_image: bool
        - categories: List[str]
    - **limit**: Số kết quả tối đa (default: 20, max: 100)
    - **offset**: Offset cho pagination (default: 0)
    
    Returns:
        - results: Danh sách SearchResult
        - total: Tổng số kết quả
        - query: Query đã search
        - mode: Chế độ search đã dùng
    """
    search_service = SearchService(db)
    
    # Validate và normalize filters
    filters = search_request.filters or {}
    
    # Convert datetime strings if needed
    if "date_from" in filters and isinstance(filters["date_from"], str):
        filters["date_from"] = datetime.fromisoformat(filters["date_from"])
    
    if "date_to" in filters and isinstance(filters["date_to"], str):
        filters["date_to"] = datetime.fromisoformat(filters["date_to"])
    
    # Perform search
    results, total = await search_service.tim_kiem_hybrid(
        user_id=current_user.id,
        query=search_request.query,
        filters=filters,
        limit=min(search_request.limit, 100),  # Max 100
        offset=search_request.offset,
        che_do=search_request.mode
    )
    
    return SearchResponse(
        results=results,
        total=total,
        query=search_request.query,
        mode=search_request.mode
    )
