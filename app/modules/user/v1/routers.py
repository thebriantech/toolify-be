from app.modules.auth.utils import check_token
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi_utils.cbv import cbv
from .schemas import ChangePassword, UserUpdate, UserRegister
from .services import UserService
from ..models import UserMongo, UserPg, UserMySQL, UserMSSQL
from app.logs import LogHandler
from app.modules.auth.permissions import access_control

router = APIRouter(prefix="/users", tags=["Users Management — Multi-Backend"])


@cbv(router)
class UserRouter:
    logger = LogHandler.get_logger("user_management")

    _mongo_svc = UserService(UserMongo, "MongoDB", logger)
    _pg_svc = UserService(UserPg, "PostgreSQL", logger)
    _mysql_svc = UserService(UserMySQL, "MySQL", logger)
    _mssql_svc = UserService(UserMSSQL, "MSSQL", logger)

    _SERVICES = {
        "mongo": _mongo_svc,
        "mongodb": _mongo_svc,
        "pg": _pg_svc,
        "postgresql": _pg_svc,
        "mysql": _mysql_svc,
        "mssql": _mssql_svc,
    }

    def _svc(self, backend: str) -> UserService:
        svc = self._SERVICES.get(backend)
        if not svc:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown backend '{backend}'. Use: {', '.join(self._SERVICES)}",
            )
        return svc

    @router.post("/{backend}/register", summary="Register user")
    @access_control(open=True)
    async def user_register(self, request: Request, backend: str, data: UserRegister):
        result = await self._svc(backend).user_register(data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{backend}/", summary="List users")
    @access_control(superuser=True)
    async def get_users(self, request: Request, backend: str):
        result = await self._svc(backend).get_users()
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{backend}/me", summary="Get current user info")
    @access_control()
    async def get_me(self, request: Request, backend: str):
        username = _get_current_username(request)
        if not username:
            raise HTTPException(status_code=401, detail="Could not validate credential")
        result = await self._svc(backend).get_user(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.get("/{backend}/{username}", summary="Get 1 user information")
    @access_control()
    async def get_user(self, request: Request, backend: str, username: str):
        result = await self._svc(backend).get_user(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.put("/{backend}/{username}", summary="Update user")
    @access_control()
    async def update_user(
        self, request: Request, backend: str, username: str, data: UserUpdate
    ):
        result = await self._svc(backend).update_user(username, data.model_dump())
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.post("/{backend}/{username}/change-password", summary="Change-password")
    @access_control()
    async def change_password(
        self, request: Request, backend: str, username: str, data: ChangePassword
    ):
        result = await self._svc(backend).change_password(
            username, data.current_password, data.new_password
        )
        return JSONResponse(status_code=result["http_code"], content=result["content"])

    @router.delete("/{backend}/delete/{username}", summary="Delete user")
    @access_control(superuser=True)
    async def user_delete(self, request: Request, backend: str, username: str):
        result = await self._svc(backend).user_delete(username)
        return JSONResponse(status_code=result["http_code"], content=result["content"])


def _get_current_username(request: Request):
    auth_header = request.headers.get("authorization")
    token = auth_header.split(" ")[1]
    result = check_token(token)
    if not result["status"]:
        return None
    return result["username"]
