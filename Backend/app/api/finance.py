"""
Finance API Endpoints - Quản lý tài chính từ notes
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, case, cast, Float

from app.database import get_db
from app.models import Note, NoteFinance, User
from app.schemas import (
    FinanceResponse,
    FinanceSummary,
    FinanceCategoryBreakdown,
    ErrorResponse
)
from app.utils.auth import get_current_user
import logging


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get(
    "/summary",
    response_model=FinanceSummary,
    responses={400: {"model": ErrorResponse}}
)
async def lay_tom_tat_tai_chinh(
    tu_ngay: Optional[datetime] = Query(None, description="Từ ngày (ISO format)"),
    den_ngay: Optional[datetime] = Query(None, description="Đến ngày (ISO format)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy tổng kết tài chính trong khoảng thời gian
    
    - **tu_ngay**: Từ ngày (optional, default: 30 ngày trước)
    - **den_ngay**: Đến ngày (optional, default: hôm nay)
    
    Returns:
        - total_income: Tổng thu nhập
        - total_expense: Tổng chi tiêu
        - balance: Số dư (income - expense)
        - transaction_count: Số giao dịch
        - date_from: Ngày bắt đầu
        - date_to: Ngày kết thúc
        - category_breakdown: Phân tích theo danh mục
    """
    # Default date range: last 30 days
    if not den_ngay:
        den_ngay = datetime.utcnow()
    
    if not tu_ngay:
        tu_ngay = den_ngay - timedelta(days=30)
    
    logger.info(f"Finance summary từ {tu_ngay} đến {den_ngay}")
    
    # Query NoteFinance với join Note để filter by user
    base_query = select(NoteFinance).join(Note).where(
        and_(
            Note.user_id == current_user.id,
            NoteFinance.transaction_date >= tu_ngay,
            NoteFinance.transaction_date <= den_ngay
        )
    )
    
    # Get all transactions
    result = await db.execute(base_query)
    transactions = result.scalars().all()
    
    # Calculate aggregations
    tong_thu = sum(
        t.amount for t in transactions 
        if t.transaction_type == "thu_nhap"
    )
    
    tong_chi = sum(
        t.amount for t in transactions 
        if t.transaction_type == "chi_tieu"
    )
    
    so_du = tong_thu - tong_chi
    so_giao_dich = len(transactions)
    
    # Category breakdown
    danh_muc_dict = {}
    for t in transactions:
        category = t.category or "Khác"
        if category not in danh_muc_dict:
            danh_muc_dict[category] = {
                "income": 0.0,
                "expense": 0.0,
                "count": 0
            }
        
        if t.transaction_type == "thu_nhap":
            danh_muc_dict[category]["income"] += t.amount
        elif t.transaction_type == "chi_tieu":
            danh_muc_dict[category]["expense"] += t.amount
        
        danh_muc_dict[category]["count"] += 1
    
    # Convert to FinanceCategoryBreakdown list
    category_breakdown = [
        FinanceCategoryBreakdown(
            category=cat,
            total_income=data["income"],
            total_expense=data["expense"],
            balance=data["income"] - data["expense"],
            transaction_count=data["count"]
        )
        for cat, data in danh_muc_dict.items()
    ]
    
    # Sort by total amount DESC
    category_breakdown.sort(
        key=lambda x: abs(x.total_income + x.total_expense),
        reverse=True
    )
    
    return FinanceSummary(
        total_income=tong_thu,
        total_expense=tong_chi,
        balance=so_du,
        transaction_count=so_giao_dich,
        date_from=tu_ngay,
        date_to=den_ngay,
        category_breakdown=category_breakdown
    )


@router.get(
    "/transactions",
    response_model=List[FinanceResponse],
    responses={400: {"model": ErrorResponse}}
)
async def lay_danh_sach_giao_dich(
    tu_ngay: Optional[datetime] = Query(None),
    den_ngay: Optional[datetime] = Query(None),
    loai_giao_dich: Optional[str] = Query(None, description="thu_nhap hoặc chi_tieu"),
    danh_muc: Optional[str] = Query(None, description="Lọc theo danh mục"),
    sap_xep: str = Query("date_desc", description="date_asc, date_desc, amount_asc, amount_desc"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Lấy danh sách giao dịch tài chính
    
    - **tu_ngay**: Từ ngày (optional)
    - **den_ngay**: Đến ngày (optional)
    - **loai_giao_dich**: thu_nhap hoặc chi_tieu (optional)
    - **danh_muc**: Lọc theo danh mục (optional)
    - **sap_xep**: Cách sắp xếp (date_asc, date_desc, amount_asc, amount_desc)
    - **limit**: Số giao dịch tối đa (default: 50, max: 100)
    - **offset**: Offset cho pagination
    
    Returns danh sách FinanceResponse
    """
    # Build query
    query = select(NoteFinance).join(Note).where(Note.user_id == current_user.id)
    
    # Filters
    if tu_ngay:
        query = query.where(NoteFinance.transaction_date >= tu_ngay)
    
    if den_ngay:
        query = query.where(NoteFinance.transaction_date <= den_ngay)
    
    if loai_giao_dich:
        query = query.where(NoteFinance.transaction_type == loai_giao_dich)
    
    if danh_muc:
        query = query.where(NoteFinance.category == danh_muc)
    
    # Sorting
    if sap_xep == "date_asc":
        query = query.order_by(NoteFinance.transaction_date.asc())
    elif sap_xep == "date_desc":
        query = query.order_by(NoteFinance.transaction_date.desc())
    elif sap_xep == "amount_asc":
        query = query.order_by(NoteFinance.amount.asc())
    elif sap_xep == "amount_desc":
        query = query.order_by(NoteFinance.amount.desc())
    else:
        query = query.order_by(NoteFinance.transaction_date.desc())
    
    # Pagination
    query = query.limit(limit).offset(offset)
    
    result = await db.execute(query)
    transactions = result.scalars().all()
    
    return [FinanceResponse.model_validate(t) for t in transactions]


@router.get(
    "/categories",
    response_model=List[FinanceCategoryBreakdown],
    responses={400: {"model": ErrorResponse}}
)
async def lay_phan_tich_theo_danh_muc(
    tu_ngay: Optional[datetime] = Query(None),
    den_ngay: Optional[datetime] = Query(None),
    loai_giao_dich: Optional[str] = Query(None, description="thu_nhap hoặc chi_tieu"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Phân tích chi tiêu/thu nhập theo danh mục
    
    - **tu_ngay**: Từ ngày (optional, default: 30 ngày trước)
    - **den_ngay**: Đến ngày (optional, default: hôm nay)
    - **loai_giao_dich**: thu_nhap hoặc chi_tieu (optional, all nếu không chỉ định)
    
    Returns danh sách FinanceCategoryBreakdown sorted theo tổng amount DESC
    """
    # Default date range
    if not den_ngay:
        den_ngay = datetime.utcnow()
    
    if not tu_ngay:
        tu_ngay = den_ngay - timedelta(days=30)
    
    # Build base query
    base_filters = and_(
        Note.user_id == current_user.id,
        NoteFinance.transaction_date >= tu_ngay,
        NoteFinance.transaction_date <= den_ngay
    )
    
    if loai_giao_dich:
        base_filters = and_(
            base_filters,
            NoteFinance.transaction_type == loai_giao_dich
        )
    
    # Aggregation query với SQLAlchemy
    # Group by category, sum amounts by type
    query = select(
        NoteFinance.category,
        func.sum(
            case(
                (NoteFinance.transaction_type == "thu_nhap", NoteFinance.amount),
                else_=0
            )
        ).label("total_income"),
        func.sum(
            case(
                (NoteFinance.transaction_type == "chi_tieu", NoteFinance.amount),
                else_=0
            )
        ).label("total_expense"),
        func.count(NoteFinance.id).label("transaction_count")
    ).join(Note).where(base_filters).group_by(NoteFinance.category)
    
    result = await db.execute(query)
    rows = result.all()
    
    # Convert to FinanceCategoryBreakdown
    breakdown = []
    for row in rows:
        category = row.category or "Khác"
        total_income = float(row.total_income or 0)
        total_expense = float(row.total_expense or 0)
        balance = total_income - total_expense
        
        breakdown.append(
            FinanceCategoryBreakdown(
                category=category,
                total_income=total_income,
                total_expense=total_expense,
                balance=balance,
                transaction_count=row.transaction_count
            )
        )
    
    # Sort by total amount (income + expense) DESC
    breakdown.sort(
        key=lambda x: abs(x.total_income + x.total_expense),
        reverse=True
    )
    
    logger.info(f"Category breakdown: {len(breakdown)} categories")
    return breakdown
