from pydantic import BaseModel, EmailStr, Field


# Dữ liệu Client gửi khi đăng ký
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=100)
    password: str = Field(min_length=8, max_length=128)


# Dữ liệu Client gửi khi đăng nhập
class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


# Thông tin tài khoản trả về Client
class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str

    model_config = {
        "from_attributes": True
    }


# Dữ liệu trả về sau khi đăng nhập
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse
