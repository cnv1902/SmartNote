"""
Authentication API endpoints
"""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import User, UserAuth
from app.schemas import (
    UserCreate, UserResponse, LoginRequest, TokenResponse,
    RefreshTokenRequest, ErrorResponse
)
from app.utils.auth import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_token, get_current_user
)


router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}}
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Đăng ký user mới
    
    - **email**: Email của user (phải unique)
    - **display_name**: Tên hiển thị
    - **password**: Mật khẩu (tối thiểu 8 ký tự)
    """
    # Kiểm tra email đã tồn tại
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email đã được sử dụng"
        )
    
    # Tạo user mới
    new_user = User(
        email=user_data.email,
        display_name=user_data.display_name,
        prefs={"language": "vi", "theme": "light", "auto_categorize": True}
    )
    
    db.add(new_user)
    await db.flush()  # Để lấy user.id
    
    # Tạo auth record
    pwd_hash = hash_password(user_data.password)
    user_auth = UserAuth(
        user_id=new_user.id,
        pwd_hash=pwd_hash
    )
    
    db.add(user_auth)
    await db.commit()
    await db.refresh(new_user)
    
    return new_user


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}}
)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Đăng nhập
    
    - **email**: Email của user
    - **password**: Mật khẩu
    
    Returns JWT access token và refresh token
    """
    # Tìm user
    result = await db.execute(
        select(User).where(User.email == login_data.email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )
    
    # Lấy auth record
    result = await db.execute(
        select(UserAuth).where(UserAuth.user_id == user.id)
    )
    user_auth = result.scalar_one_or_none()
    
    if not user_auth or not verify_password(login_data.password, user_auth.pwd_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )
    
    # Tạo tokens
    access_token = create_access_token(data={"sub": user.id})
    refresh_token = create_refresh_token(data={"sub": user.id})
    
    # Lưu refresh token
    user_auth.current_refresh_token = refresh_token
    user_auth.token_expiry_utc = datetime.now(timezone.utc) + timedelta(days=7)
    
    # Update last_active
    user.last_active_utc = datetime.now(timezone.utc)
    
    await db.commit()
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={401: {"model": ErrorResponse}}
)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token
    
    - **refresh_token**: Refresh token từ /login
    """
    try:
        payload = decode_token(refresh_data.refresh_token)
        
        # Check token type
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token type không hợp lệ"
            )
        
        # Extract user_id from 'sub' (convert string to int)
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token không chứa user_id"
            )
        
        user_id: int = int(user_id_str)
        
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token không hợp lệ"
        )
    
    # Verify refresh token trong database
    result = await db.execute(
        select(UserAuth).where(UserAuth.user_id == user_id)
    )
    user_auth = result.scalar_one_or_none()
    
    if not user_auth or user_auth.current_refresh_token != refresh_data.refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token không hợp lệ"
        )
    
    if user_auth.token_expiry_utc and user_auth.token_expiry_utc < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token đã hết hạn"
        )
    
    # Tạo access token mới
    access_token = create_access_token(data={"sub": user_id})
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_data.refresh_token,
        token_type="bearer"
    )


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Đăng xuất - vô hiệu hóa refresh token
    """
    result = await db.execute(
        select(UserAuth).where(UserAuth.user_id == current_user.id)
    )
    user_auth = result.scalar_one_or_none()
    
    if user_auth:
        user_auth.current_refresh_token = None
        user_auth.token_expiry_utc = None
        await db.commit()
    
    return {"message": "Đã đăng xuất thành công"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Lấy thông tin user hiện tại
    """
    return current_user
