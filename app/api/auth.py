from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from app.core.dependencies import get_current_user
from app.core.dependencies import require_admin

from app.database.connection import get_db
from app.models.user import User

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# API đăng ký tài khoản
@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):

    # Kiểm tra username hoặc email đã tồn tại
    existing_user = db.query(User).filter(
        or_(
            User.username == request.username,
            User.email == request.email
        )
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username hoặc email đã tồn tại"
        )

    # Mã hóa mật khẩu
    hashed_password = hash_password(request.password)

    # Tạo tài khoản mới
    new_user = User(
        username=request.username,
        email=request.email,
        password_hash=hashed_password,
        role="user"
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Username hoặc email đã tồn tại"
        )

    return new_user


# API đăng nhập
@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    # Tìm tài khoản theo username hoặc email
    user = db.query(User).filter(
        or_(
            User.username == request.username,
            User.email == request.username
        )
    ).first()

    # Kiểm tra tài khoản và mật khẩu
    if not user or not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Tên đăng nhập hoặc mật khẩu không chính xác",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Tạo JWT Token
    access_token = create_access_token({
        "sub": str(user.id),
        "role": user.role
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

# API lấy thông tin người dùng đang đăng nhập
@router.get("/me", response_model=UserResponse)
def get_my_account(
    current_user: User = Depends(get_current_user)
):
    return current_user

# API kiểm tra quyền Admin
@router.get("/admin-test")
def admin_test(
    current_admin: User = Depends(require_admin)
):
    return {
        "status": "success",
        "message": "Bạn có quyền Admin",
        "username": current_admin.username,
        "role": current_admin.role
    }
