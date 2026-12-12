# News-Management | Nhiệm vụ 17

Backend quản lý tin tức bằng Python, FastAPI và SQLAlchemy. MySQL là cơ sở dữ liệu chính. SQLite dùng được khi chạy thử trên máy cá nhân.

## Phân công nhóm

| Thành viên | Phần việc | Nhánh |
| --- | --- | --- |
| [UTKiet5278](https://github.com/UTKiet5278) | Cấu trúc FastAPI, biến môi trường, MySQL, schema xác thực, đăng ký/đăng nhập và quyền admin | `utkiet5278/nen-tang-auth` |
| [ThanhXCL](https://github.com/ThanhXCL) | API đọc tin, quản trị tin gồm thêm/sửa/xóa/tìm kiếm/sắp xếp, quản lý ảnh và kiểm thử tích hợp | `nv17/tin-tuc-va-tep` |

Nhánh tin tức và tệp kế thừa nhánh nền tảng. Bảng mô tả phân công. Lịch sử Git thể hiện tác giả và người gửi thay đổi.

## Cài đặt

Cần Python 3.11 trở lên. Chạy trong thư mục chứa README:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c 'import secrets; print(secrets.token_hex(48))'
```

Lưu giá trị sinh ra vào `JWT_SECRET_KEY` trong `.env`. Chỉnh các biến `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` theo máy. Với MySQL, dùng tài khoản quản lý MySQL để chạy `news_management.sql` và cấp quyền database cho tài khoản ứng dụng. Với SQLite, đặt `DATABASE_URL=sqlite:///./news_management.db`.

```sh
python -m app.bootstrap --admin quantri --email quantri@example.com
uvicorn app.main:app --reload
```

Lệnh bootstrap tạo bảng, thêm danh mục mặc định và hỏi mật khẩu quản trị qua Terminal. Nếu chỉ cần khởi tạo dữ liệu, chạy `python -m app.bootstrap`. Tài khoản đăng ký qua API có quyền `user`.

Mở Swagger tại http://127.0.0.1:8000/docs. Gọi `POST /api/auth/login` rồi nhập `access_token` vào nút **Authorize**. Kiểm tra kết nối qua `GET /health/database`.

## Cấu trúc

- `app/api` định nghĩa endpoint và phân quyền.
- `app/schemas` định nghĩa Request/Response bằng Pydantic.
- `app/models` và `app/database` định nghĩa bảng và kết nối.
- `app/core` nạp biến môi trường, ký JWT và xác định quyền.
- `engine` và `SessionLocal` dùng chung trong ứng dụng. Mỗi yêu cầu có một phiên cơ sở dữ liệu riêng.
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`, `UPLOAD_DIR` và `MAX_FILE_SIZE` cấu hình tuổi token, thư mục ảnh và giới hạn upload.

## API chính

| Quyền | Phương thức và đường dẫn | Request / Response |
| --- | --- | --- |
| Public | `POST /api/auth/register` | JSON `username`, `email`, `password`. Trả tài khoản, HTTP 201 |
| Public | `POST /api/auth/login` | JSON `username` (tên hoặc email), `password`. Trả JWT và tài khoản |
| Bearer | `GET /api/auth/me` | Trả tài khoản hiện tại |
| Public | `GET /api/news/`, `GET /api/news/search` | Lọc, sắp xếp và trả tin đã xuất bản |
| Public | `GET /api/news/{id}` | Trả chi tiết tin đã xuất bản |
| Admin | `GET /api/news/admin/search` | Quản lý cả tin nháp và tin đã xuất bản. Có bộ lọc `status` |
| Admin | `POST /api/news/` | JSON `title`, `content`, `category_id`, `status`, `thumbnail_file_id` tùy chọn. Trả tin mới |
| Admin | `PUT /api/news/{id}`, `DELETE /api/news/{id}` | Cập nhật các trường được gửi hoặc xóa tin |
| Admin | `POST /api/files/upload` | Multipart trường `file`. Nhận JPEG, PNG, WebP. Trả ID và thông tin ảnh |
| Admin | `DELETE /api/files/{id}` | Xóa ảnh chưa được tin nào sử dụng |
| Public | `GET /api/files/{id}` | Trả ảnh đang gắn với ít nhất một tin đã xuất bản |

Bộ lọc tin nhận `keyword`, `category_id`, `sort_by=created_at|updated_at|title`, `order=asc|desc`, `limit` (1–100) và `offset`. Lỗi API trả trường `detail`.

## Kiểm thử

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

Kiểm thử dùng database và thư mục ảnh tạm thời, đi qua đăng ký, đăng nhập, phân quyền, quản lý tin, lọc/sắp xếp và upload/xóa ảnh.
