import argparse
from getpass import getpass

from sqlalchemy import select

from app.core.security import hash_password
from app.database.connection import Base, SessionLocal, engine
from app.models import Category, User
from app.schemas.auth import RegisterRequest

CATEGORIES = ("Công nghệ", "Giáo dục", "Kinh doanh")


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo bảng, danh mục và tài khoản quản trị.")
    parser.add_argument("--admin", metavar="USERNAME")
    parser.add_argument("--email")
    args = parser.parse_args()
    if bool(args.admin) != bool(args.email):
        parser.error("Dùng --admin và --email cùng nhau.")
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        for name in CATEGORIES:
            if not db.scalar(select(Category.id).where(Category.name == name)):
                db.add(Category(name=name))
        if args.admin:
            request = RegisterRequest(
                username=args.admin, email=args.email, password=getpass("Mật khẩu quản trị: "),
            )
            if db.scalar(select(User).where(
                (User.username == request.username) | (User.email == request.email)
            )):
                parser.error("Tên đăng nhập hoặc email đã tồn tại.")
            db.add(User(
                username=request.username, email=request.email,
                password_hash=hash_password(request.password), role="admin",
            ))
    print("Khởi tạo dữ liệu thành công.")


if __name__ == "__main__":
    main()
