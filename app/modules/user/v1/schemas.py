from typing import Union, List, Type, Optional
from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    username: str
    user_group: str
    email: str
    password: str

class UserUpdate(BaseModel):
    user_group: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None

class ChangePassword(BaseModel):
    current_password: str
    new_password: str

class UserResponse(BaseModel):
    username: str
    email: str
    user_group: str
    auth_provider: Optional[str] = None
    avatar_url: Optional[str] = None

class UserListResponse(BaseModel):
    users: list[UserResponse]
    total: int