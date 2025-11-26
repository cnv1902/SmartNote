"""
Reports API Endpoints - Tạo báo cáo định kỳ
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.schemas import ReportResponse, ErrorResponse
from app.utils.auth import get_current_user
from app.services.report_service import ReportService


router = APIRouter()


@router.get(
    "/weekly",
    response_model=ReportResponse,
    responses={400: {"model": ErrorResponse}}
)
async def tao_bao_cao_tuan(
    tu_ngay: Optional[datetime] = Query(None, description="Từ ngày (default: 7 ngày trước)"),
    den_ngay: Optional[datetime] = Query(None, description="Đến ngày (default: hôm nay)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tạo báo cáo tuần
    
    - **tu_ngay**: Từ ngày (optional, default: 7 ngày trước)
    - **den_ngay**: Đến ngày (optional, default: hôm nay)
    
    Returns báo cáo với:
    - period: Kỳ báo cáo
    - statistics: Thống kê notes
    - financial_summary: Tổng hợp tài chính
    - events_summary: Tổng hợp sự kiện
    - locations: Địa điểm thường xuyên
    - data_quality: Đánh giá chất lượng data
    - ai_insights: Phân tích từ AI (markdown format)
    """
    report_service = ReportService(db)
    
    bao_cao = await report_service.tao_bao_cao_tuan(
        user_id=current_user.id,
        tu_ngay=tu_ngay,
        den_ngay=den_ngay
    )
    
    return ReportResponse(**bao_cao)


@router.get(
    "/monthly",
    response_model=ReportResponse,
    responses={400: {"model": ErrorResponse}}
)
async def tao_bao_cao_thang(
    thang: Optional[int] = Query(None, ge=1, le=12, description="Tháng (1-12, default: tháng hiện tại)"),
    nam: Optional[int] = Query(None, ge=2020, le=2100, description="Năm (default: năm hiện tại)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tạo báo cáo tháng
    
    - **thang**: Tháng (1-12, optional, default: tháng hiện tại)
    - **nam**: Năm (optional, default: năm hiện tại)
    
    Returns báo cáo tháng với cấu trúc giống weekly report
    """
    report_service = ReportService(db)
    
    bao_cao = await report_service.tao_bao_cao_thang(
        user_id=current_user.id,
        thang=thang,
        nam=nam
    )
    
    return ReportResponse(**bao_cao)
