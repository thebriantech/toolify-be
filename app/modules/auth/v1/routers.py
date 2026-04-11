from fastapi import Query
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from fastapi_utils.cbv import cbv
from .schemas import LoginRequest, OAuthLoginURL
from ..services import AuthService, OAuthService
from app.utils.status_code import StatusCode
from app.logs import LogHandler
from ..permissions import access_control

router = APIRouter(prefix="/auth", tags=["Authentication"])


@cbv(router)
class AuthRouter:
    logger = LogHandler.get_logger("auth")
    auth_service = AuthService(logger)
    oauth_service = OAuthService(logger)

    @router.post("/login")
    @access_control(open=True)
    async def user_login(
            self,
            request: Request,
            login_request: LoginRequest
        ):
        """
        Authenticates a user and returns a JWT access token.

        Args:
            request (Request): The incoming request.
            login_request (LoginRequest): The login credentials.

        Returns:
            JSONResponse: Access token on success, error details on failure.
        """
        self.logger.info("====User Login====")
        result = await self.auth_service.user_login(login_request.model_dump())
        self.logger.info(f"Login result: {result}")
        return JSONResponse(
            status_code=result["http_code"],
            content=result["content"],
            headers={"WWW-Authenticate": "Bearer"}
        )

    @router.get("/check-login")
    @access_control()
    async def check_login(
            self,
            request: Request
        ):
        """
        Validates the current user's authentication token.

        Args:
            request (Request): The incoming request with authorization header.

        Returns:
            JSONResponse: Confirmation that the user is logged in.
        """
        status = StatusCode.SUCCESS.response()
        status["content"]["detail"] = "You are logged in"
        return JSONResponse(
            status_code=status["http_code"],
            content=status["content"],
            headers={"WWW-Authenticate": "Bearer"}
        )

    @router.get("/oauth/{provider}/login")
    @access_control(open=True)
    async def oauth_login_redirect(self, request: Request, provider: str):
        """Return URL for Frontend redirect user to login Google/GitHub."""
        self.logger.info(f"==== OAuth Login Redirect: {provider} ====")
        result = self.oauth_service.get_login_url(provider)
        if result["http_code"] == 200:
            url_model = OAuthLoginURL(url=result["content"]["detail"], provider=provider)
            result["content"]["detail"] = url_model.model_dump()
        return JSONResponse(
            status_code=result["http_code"],
            content=result["content"]
        )

    @router.get("/oauth/{provider}/callback")
    @access_control(open=True)
    async def oauth_callback(self, request: Request, provider: str, code: str = Query(...)):
        """Receive code form Google/GitHub, exchange for token, find/create user, provide JWT."""
        self.logger.info(f"==== OAuth Callback: {provider} ====")
        # 1. Exchange code for user information from provider
        oauth_res = await self.oauth_service.verify_oauth_code(provider, code)
        if oauth_res["http_code"] != 200:
            return JSONResponse(
                status_code=oauth_res["http_code"],
                content=oauth_res["content"]
            )
        # 2. Find/create user in DB, the provide JWT
        oauth_user_info = oauth_res["content"]["detail"]
        result = await self.auth_service.oauth_login(oauth_user_info)
        return JSONResponse(
            status_code=result["http_code"],
            content=result["content"],
            headers={"WWW-Authenticate": "Bearer"}
        )
