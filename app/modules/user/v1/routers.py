from app.modules.auth.utils import check_token
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi_utils.cbv import cbv
from .schemas import ChangePassword, UserUpdate, UserRegister
from .services import UserService
from ..models import UserPg
from app.logs import LogHandler
from app.modules.auth.permissions import access_control

router = APIRouter(prefix="/users", tags=["Users Management"])


@cbv(router)
class UserRouter:
    logger = LogHandler.get_logger("user_management")
    _pg_svc = UserService(UserPg, "PostgreSQL", logger)

    @router.post("/register", summary="Register user")
    @access_control(open=True)
    async def user_register(self, request: Request, data: UserRegister):
        result = await self._pg_svc.user_register(data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/", summary="List users")
    @access_control(superuser=True)
    async def get_users(self, request: Request):
        result = await self._pg_svc.get_users()
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/me", summary="Get current user info")
    @access_control()
    async def get_me(self, request: Request):
        username = _get_current_username(request)
        if not username:
            raise HTTPException(status_code=401, detail="Could not validate credential")
        result = await self._pg_svc.get_user(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{username}", summary="Get 1 user information")
    @access_control()
    async def get_user(self, request: Request, username: str):
        result = await self._pg_svc().get_user(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.put("/{username}", summary="Update user")
    @access_control()
    async def update_user(
        self, request: Request, username: str, data: UserUpdate
    ):
        result = await self._pg_svc.update_user(username, data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.post("/{username}/change-password", summary="Change-password")
    @access_control()
    async def change_password(
        self, request: Request, username: str, data: ChangePassword
    ):
        result = await self._pg_svc.change_password(
            username, data.current_password, data.new_password
        )
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.delete("/{username}", summary="Delete user")
    @access_control(superuser=True)
    async def user_delete(self, request: Request, username: str):
        result = await self._pg_svc.user_delete(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])


def _get_current_username(request: Request):
    auth_header = request.headers.get("authorization")
    token = auth_header.split(" ")[1]
    result = check_token(token)
    if not result["status"]:
        return None
    return result["username"]
