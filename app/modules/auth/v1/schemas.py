from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str

class OAuthLoginURL(BaseModel):
    """URL redirect to OAuth Provider."""
    url: str
    provider: str

class OAuthCallbackResponse(BaseModel):
    """Result after callback successful."""
    access_token: str
    token_type: str = "bearer"
    is_new_user: bool
    user: dict