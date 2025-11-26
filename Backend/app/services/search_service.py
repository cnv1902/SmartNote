"""
Search Service - Hybrid Search với Vector + Full-text + Metadata
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, text
from sqlalchemy.sql import Select

from app.models import Note, Tag
from app.schemas import SearchResult
from app.services.ai_client import AIClientFactory
from app.config import settings
import logging


logger = logging.getLogger(__name__)


class SearchService:
    """Service xử lý hybrid search trên notes"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_client = None  # Lazy init trong generate_embedding
    
    async def tim_kiem_hybrid(
        self,
        user_id: int,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 20,
        offset: int = 0,
        che_do: str = "hybrid"  # hybrid, vector, fulltext, metadata
    ) -> Tuple[List[SearchResult], int]:
        """
        Tìm kiếm hybrid kết hợp nhiều phương pháp
        
        Args:
            user_id: ID của user
            query: Query string
            filters: Filters bổ sung (tags, date_range, location, etc.)
            limit: Số kết quả tối đa
            offset: Offset cho pagination
            che_do: Chế độ tìm kiếm (hybrid/vector/fulltext/metadata)
        
        Returns:
            Tuple (danh sách SearchResult, tổng số kết quả)
        """
        filters = filters or {}
        
        if che_do == "vector":
            return await self._tim_kiem_vector(user_id, query, filters, limit, offset)
        elif che_do == "fulltext":
            return await self._tim_kiem_fulltext(user_id, query, filters, limit, offset)
        elif che_do == "metadata":
            return await self._tim_kiem_metadata(user_id, filters, limit, offset)
        else:  # hybrid
            return await self._tim_kiem_hybrid_advanced(user_id, query, filters, limit, offset)
    
    async def _tim_kiem_vector(
        self,
        user_id: int,
        query: str,
        filters: Dict[str, Any],
        limit: int,
        offset: int
    ) -> Tuple[List[SearchResult], int]:
        """
        Vector search với pgvector (cosine distance)
        
        Sử dụng embedding của query để tìm notes tương tự
        """
        logger.info(f"Vector search cho query: '{query}'")
        
        # Generate embedding cho query
        try:
            if not self.embedding_client:
                self.embedding_client = AIClientFactory.get_embedding_client()
            query_embedding = await self.embedding_client.generate_embedding(query)
            # Accept any dimension from embedding model (768, 1536, etc.)
            logger.info(f"Generated query embedding: {len(query_embedding)} dimensions")
            if len(query_embedding) == 0:
                logger.error("Embedding generation failed: empty vector")
                return [], 0
        except Exception as e:
            logger.error(f"Lỗi khi tạo embedding: {e}")
            return [], 0
        
        # Build base query
        base_query = select(Note).where(
            and_(
                Note.user_id == user_id,
                Note.embedding.isnot(None)  # Chỉ lấy notes có embedding
            )
        )
        
        # Apply filters
        base_query = self._apply_filters(base_query, filters)
        
        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Vector search with JSONB cosine distance function
        # Convert query embedding to JSONB format
        import json
        query_embedding_json = json.dumps(query_embedding)
        
        search_query = base_query.order_by(
            text(f"cosine_distance_jsonb(embedding, '{query_embedding_json}'::jsonb)")
        ).limit(limit).offset(offset)
        
        result = await self.db.execute(search_query)
        notes = result.scalars().all()
        
        # Convert sang SearchResult
        search_results = []
        for note in notes:
            search_results.append(
                SearchResult(
                    note_id=note.id,
                    title=note.title,
                    content_snippet=self._tao_snippet(note.content, query),
                    relevance_score=0.0,  # TODO: Calculate actual cosine similarity
                    match_type="vector",
                    created_utc=note.created_utc,
                    note_type=note.note_type,
                    has_image=note.image_filename is not None
                )
            )
        
        logger.info(f"Vector search tìm thấy {len(search_results)}/{total} notes")
        return search_results, total
    
    async def _tim_kiem_fulltext(
        self,
        user_id: int,
        query: str,
        filters: Dict[str, Any],
        limit: int,
        offset: int
    ) -> Tuple[List[SearchResult], int]:
        """
        Full-text search với PostgreSQL to_tsvector và ts_rank
        
        Search trên search_content column (title + clean_text_content + ocr_text)
        """
        logger.info(f"Full-text search cho query: '{query}'")
        
        # Build base query
        base_query = select(Note).where(
            and_(
                Note.user_id == user_id,
                Note.search_content.isnot(None)
            )
        )
        
        # Apply filters
        base_query = self._apply_filters(base_query, filters)
        
        # Full-text search với ts_rank
        # search_content đã là tsvector (hoặc sẽ convert bằng to_tsvector)
        ts_query = query.replace(" ", " & ")  # AND logic
        
        # Add full-text filter
        base_query = base_query.where(
            text(f"search_content @@ to_tsquery('vietnamese', :query)")
        ).params(query=ts_query)
        
        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Order by ts_rank
        search_query = base_query.order_by(
            text(f"ts_rank(search_content, to_tsquery('vietnamese', :query)) DESC")
        ).params(query=ts_query).limit(limit).offset(offset)
        
        result = await self.db.execute(search_query)
        notes = result.scalars().all()
        
        # Convert sang SearchResult
        search_results = []
        for note in notes:
            search_results.append(
                SearchResult(
                    note_id=note.id,
                    title=note.title,
                    content_snippet=self._tao_snippet(note.content, query),
                    relevance_score=0.0,  # TODO: Extract ts_rank value
                    match_type="fulltext",
                    created_utc=note.created_utc,
                    note_type=note.note_type,
                    has_image=note.image_filename is not None
                )
            )
        
        logger.info(f"Full-text search tìm thấy {len(search_results)}/{total} notes")
        return search_results, total
    
    async def _tim_kiem_metadata(
        self,
        user_id: int,
        filters: Dict[str, Any],
        limit: int,
        offset: int
    ) -> Tuple[List[SearchResult], int]:
        """
        Metadata search - tìm kiếm chỉ dựa trên filters (tags, location, date, etc.)
        """
        logger.info(f"Metadata search với filters: {filters}")
        
        # Build query
        query = select(Note).where(Note.user_id == user_id)
        
        # Apply all filters
        query = self._apply_filters(query, filters)
        
        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0
        
        # Order by updated_at DESC
        query = query.order_by(Note.updated_at.desc()).limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        notes = result.scalars().all()
        
        # Convert sang SearchResult
        search_results = []
        for note in notes:
            search_results.append(
                SearchResult(
                    note_id=note.id,
                    title=note.title,
                    content_snippet=self._tao_snippet(note.content, ""),
                    relevance_score=1.0,
                    match_type="metadata",
                    created_utc=note.created_utc,
                    note_type=note.note_type,
                    has_image=note.image_filename is not None
                )
            )
        
        logger.info(f"Metadata search tìm thấy {len(search_results)}/{total} notes")
        return search_results, total
    
    async def _tim_kiem_hybrid_advanced(
        self,
        user_id: int,
        query: str,
        filters: Dict[str, Any],
        limit: int,
        offset: int
    ) -> Tuple[List[SearchResult], int]:
        """
        Hybrid search kết hợp vector + full-text với weighted ranking
        
        Algorithm:
        1. Chạy vector search → điểm vector
        2. Chạy full-text search → điểm fulltext
        3. Merge kết quả với weighted average
        4. Sort theo điểm tổng hợp
        """
        logger.info(f"Hybrid search cho query: '{query}'")
        
        # Weight cho từng phương pháp (có thể config)
        VECTOR_WEIGHT = 0.6
        FULLTEXT_WEIGHT = 0.4
        
        # 1. Vector search (lấy nhiều hơn limit để merge)
        vector_results, _ = await self._tim_kiem_vector(
            user_id, query, filters, limit * 2, 0
        )
        
        # 2. Full-text search
        fulltext_results, _ = await self._tim_kiem_fulltext(
            user_id, query, filters, limit * 2, 0
        )
        
        # 3. Merge results với weighted scoring
        note_scores: Dict[int, Dict[str, Any]] = {}
        
        # Add vector results
        for idx, result in enumerate(vector_results):
            note_id = result.note_id
            # Normalize score: rank 1 = 1.0, rank N = 1/N
            vector_score = 1.0 / (idx + 1)
            
            note_scores[note_id] = {
                "result": result,
                "vector_score": vector_score,
                "fulltext_score": 0.0,
                "matched_fields": set(result.matched_fields)
            }
        
        # Add fulltext results
        for idx, result in enumerate(fulltext_results):
            note_id = result.note_id
            fulltext_score = 1.0 / (idx + 1)
            
            if note_id in note_scores:
                note_scores[note_id]["fulltext_score"] = fulltext_score
                note_scores[note_id]["matched_fields"].update(result.matched_fields)
            else:
                note_scores[note_id] = {
                    "result": result,
                    "vector_score": 0.0,
                    "fulltext_score": fulltext_score,
                    "matched_fields": set(result.matched_fields)
                }
        
        # 4. Calculate combined score và sort
        combined_results = []
        for note_id, data in note_scores.items():
            combined_score = (
                data["vector_score"] * VECTOR_WEIGHT +
                data["fulltext_score"] * FULLTEXT_WEIGHT
            )
            
            result = data["result"]
            result.relevance_score = combined_score
            result.match_type = "hybrid"
            
            combined_results.append(result)
        
        # Sort by combined score DESC
        combined_results.sort(key=lambda x: x.relevance_score, reverse=True)
        
        # Apply pagination
        total = len(combined_results)
        paginated_results = combined_results[offset:offset + limit]
        
        logger.info(f"Hybrid search tìm thấy {len(paginated_results)}/{total} notes")
        return paginated_results, total
    
    def _apply_filters(self, query: Select, filters: Dict[str, Any]) -> Select:
        """
        Apply filters vào query
        
        Filters:
        - tags: List[str] - Filter theo tag names
        - note_type: str - Filter theo loại note
        - date_from: datetime - Từ ngày
        - date_to: datetime - Đến ngày
        - has_location: bool - Có GPS location hay không
        - location_radius: Dict - {"lat": float, "lon": float, "radius_km": float}
        - has_image: bool - Có ảnh hay không
        - categories: List[str] - Filter theo categories từ extracted_data
        """
        # Tags filter
        if "tags" in filters and filters["tags"]:
            tag_names = filters["tags"]
            query = query.join(Note.tags).where(Tag.name.in_(tag_names))
        
        # Note type filter
        if "note_type" in filters:
            query = query.where(Note.note_type == filters["note_type"])
        
        # Date range filter
        if "date_from" in filters:
            query = query.where(Note.created_at >= filters["date_from"])
        
        if "date_to" in filters:
            query = query.where(Note.created_at <= filters["date_to"])
        
        # Location filter
        if "has_location" in filters and filters["has_location"]:
            # GPS data nằm trong image_metadata JSONB
            query = query.where(
                Note.image_metadata['gps'].isnot(None)
            )
        
        # Location radius filter - TODO: cần extract GPS từ JSONB và dùng PostGIS
        if "location_radius" in filters:
            # Skip location radius filter vì cần PostGIS extension
            # GPS data nằm trong image_metadata['gps']
            logger.warning("Location radius filter chưa được implement - cần PostGIS")
            pass
        
        # Has image filter
        if "has_image" in filters:
            if filters["has_image"]:
                query = query.where(Note.image_filename.isnot(None))
            else:
                query = query.where(Note.image_filename.is_(None))
        
        # Categories filter (JSONB)
        if "categories" in filters and filters["categories"]:
            categories = filters["categories"]
            # PostgreSQL JSONB array contains query - fix syntax
            for cat in categories:
                query = query.where(
                    Note.extracted_data['categories'].astext.contains(cat)
                )
        
        return query
    
    def _tao_snippet(self, content: str, query: str, max_length: int = 200) -> str:
        """
        Tạo snippet từ content với highlight query
        
        Args:
            content: Nội dung HTML
            query: Search query
            max_length: Độ dài tối đa của snippet
        
        Returns:
            Snippet text (plain text, không HTML)
        """
        if not content:
            return ""
        
        # Strip HTML tags (simple approach)
        import re
        clean_text = re.sub(r'<[^>]+>', '', content)
        
        # Nếu query rỗng, return first N chars
        if not query:
            return clean_text[:max_length] + ("..." if len(clean_text) > max_length else "")
        
        # Tìm vị trí xuất hiện đầu tiên của query (case-insensitive)
        query_lower = query.lower()
        text_lower = clean_text.lower()
        
        pos = text_lower.find(query_lower)
        
        if pos == -1:
            # Không tìm thấy query → return first N chars
            return clean_text[:max_length] + ("..." if len(clean_text) > max_length else "")
        
        # Lấy context xung quanh query
        start = max(0, pos - max_length // 2)
        end = min(len(clean_text), pos + len(query) + max_length // 2)
        
        snippet = clean_text[start:end]
        
        # Add ellipsis
        if start > 0:
            snippet = "..." + snippet
        if end < len(clean_text):
            snippet = snippet + "..."
        
        return snippet
