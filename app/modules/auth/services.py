from urllib.parse import urlencode

import httpx
from sqlalchemy import false

from app.modules.user.models import get_user_model
from app.utils import ConfigManager
from app.utils.status_code import StatusCode

from .utils import create_access_token, verify_password
from .v1.schemas import LoginResponse, OAuthCallbackResponse


class AuthService:
    def __init__(self, logger):
        self.logger = logger

    async def user_login(self, user_data):
        try:
            UserModel = get_user_model()
            user = await UserModel.find_one({"username": user_data["username"]})
            if not user["status"] or len(user.get("result", [])) == 0:
                self.logger.error(f"Username {user_data['username']} does not exist")
                status = StatusCode.ITEM_NOT_FOUND_ERROR.response()
                status["content"]["detail"] = (
                    f"Username {user_data['username']} does not exist"
                )
                return status

            # Verify password
            stored_hash = user["result"].get("hashed_password", "")
            if not verify_password(user_data["password"], stored_hash):
                self.logger.error(f"Invalid password for {user_data['username']}")
                status = StatusCode.UNAUTHORIZED.response()
                status["content"]["detail"] = "Invalid username or password"
                return status

            access_token = create_access_token({"sub": user["result"]["username"]})

            self.logger.success("Login success")
            status = StatusCode.SUCCESS.response()
            login_response = LoginResponse(access_token=access_token)
            status["content"]["detail"] = login_response.model_dump()
            return status

        except Exception as e:
            self.logger.error(e)
            status = StatusCode.UNKNOWN_ERROR.response()
            status["content"]["detail"] = str(e)
            return status

    async def oauth_login(self, oauth_user_info: dict):
        try:
            UserModel = get_user_model()
            # Find user by provider and provider_id
            query = {
                "auth_provider": oauth_user_info["provider"],
                "provider_id": str(oauth_user_info["provider_id"]),
            }
            user = await UserModel.find_one(query)
            is_new_user = False
            username = ""
            # Handle case new user
            if not user["status"] or len(user.get("result", [])) == 0:
                # Create username from email and id:
                email = oauth_user_info.get("email") or "oauth_user"
                base_username = email.split("@")[0]
                provider_short_id = str(oauth_user_info["provider_id"])[:5]
                username = f"{base_username}_{provider_short_id}"
                new_user_data = {
                    "username": username,
                    "user_group": "User",
                    "email": oauth_user_info.get("email", ""),
                    "hashed_password": "",
                    "auth_provider": oauth_user_info["provider"],
                    "provider_id": str(oauth_user_info["provider_id"]),
                    "avatar_url": oauth_user_info.get("avatar_url", ""),
                }
                insert_res = await UserModel.insert_one(new_user_data)
                if not insert_res["status"]:
                    self.logger.error(f"Failed to insert oauth user: {insert_res}")
                    status = StatusCode.UNKNOWN_ERROR.response()
                    status["content"]["detail"] = "Failed to create new user via OAuth"
                    return status
                is_new_user = True

            # Handle case old user
            else:
                username = user["result"]["username"]

            # Generate JWT Access Token
            access_token = create_access_token({"sub": username})

            oauth_res = OAuthCallbackResponse(
                access_token=access_token,
                is_new_user=is_new_user,
                user={
                    "username": username,
                    "email": oauth_user_info.get("email", ""),
                    "name": oauth_user_info.get("name", ""),
                    "avatar_url": oauth_user_info.get("avatar_url", ""),
                },
            )

            status = StatusCode.SUCCESS.response()
            status["content"]["detail"] = oauth_res.model_dump()
            return status
        except Exception as e:
            self.logger.error(e)
            status = StatusCode.UNKNOWN_ERROR.response()
            status["content"]["detail"] = str(e)
            return status


class OAuthService:
    def __init__(self, logger):
        self.logger = logger

    def get_login_url(self, provider: str) -> str:
        cfg = ConfigManager.config
        if provider == "google":
            if not cfg.google_client_id:
                status = StatusCode.UNKNOWN_ERROR.response()
                status["content"]["detail"] = "Google Client ID not configured"
                return status
            params = {
                "client_id": cfg.google_client_id,
                "redirect_uri": cfg.google_redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "access_type": "offline",
                "prompt": "consent",
            }
            status = StatusCode.SUCCESS.response()
            status["content"]["detail"] = (
                f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
            )
            return status
        elif provider == "github":
            if not cfg.github_client_id:
                status = StatusCode.UNKNOWN_ERROR.response()
                status["content"]["detail"] = "Github Client ID not configured"
                return status
            params = {
                "client_id": cfg.github_client_id,
                "redirect_uri": cfg.github_redirect_uri,
                "scope": "read:user user:email",
            }
            status = StatusCode.SUCCESS.response()
            status["content"]["detail"] = (
                f"https://github.com/login/oauth/authorize?{urlencode(params)}"
            )
            return status
        status = StatusCode.BAD_REQUEST.response()
        status["content"]["detail"] = f"Unsupported provider: {provider}"
        return status

    async def verify_oauth_code(self, provider: str, code: str) -> dict:
        cfg = ConfigManager.config
        async with httpx.AsyncClient() as client:
            if provider == "google":
                token_res = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "client_id": cfg.google_client_id,
                        "client_secret": cfg.google_client_secret,
                        "code": code,
                        "grant_type": "authorization_code",
                        "redirect_uri": cfg.google_redirect_uri,
                    },
                )
                if token_res.status_code != 200:
                    self.logger.error(f"Google token error: {token_res.text}")
                    status = StatusCode.BAD_REQUEST.response()
                    status["content"]["detail"] = "Invalid Google OAuth code"
                    return status
                access_token = token_res.json()["access_token"]
                user_res = await client.get(
                    "https://www.googleapis.com/oauth2/v2/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if user_res.status_code != 200:
                    status = StatusCode.BAD_REQUEST.response()
                    status["content"]["detail"] = "Failed to fetch Google user info"
                    return status
                user_info = user_res.json()
                status = StatusCode.SUCCESS.response()
                status["content"]["detail"] = {
                    "provider": "google",
                    "provider_id": str(user_info["id"]),
                    "email": user_info.get("email"),
                    "name": user_info.get("name", ""),
                    "avatar_url": user_info.get("picture", ""),
                }
                return status

            elif provider == "github":
                token_res = await client.post(
                    "https://github.com/login/oauth/access_token",
                    data={
                        "client_id": cfg.github_client_id,
                        "client_secret": cfg.github_client_secret,
                        "code": code,
                        "redirect_uri": cfg.github_redirect_uri,
                    },
                    headers={"Accept": "application/json"},
                )
                if token_res.status_code != 200 or "error" in token_res.json():
                    self.logger.error(f"GitHub token error: {token_res.text}")
                    status = StatusCode.BAD_REQUEST.response()
                    status["content"]["detail"] = "Invalid GitHub OAuth code"
                    return status
                access_token = token_res.json()["access_token"]
                user_res = await client.get(
                    "https://api.github.com/user",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                    },
                )
                if user_res.status_code != 200:
                    status = StatusCode.BAD_REQUEST.response()
                    status["content"]["detail"] = "Failed to fetch GitHub user info"
                    return status
                user_info = user_res.json()
                email = user_info.get("email")
                if not email:
                    email_res = await client.get(
                        "https://api.github.com/user/emails",
                        headers={
                            "Authorization": f"Bearer {access_token}",
                            "Accept": "application/vnd.github.v3+json",
                        },
                    )
                    if email_res.status_code == 200:
                        emails = email_res.json()
                        primary_email = next(
                            (e for e in emails if e.get("primary")), None
                        )
                        if primary_email:
                            email = primary_email.get("email")
                        elif len(emails) > 0:
                            email = emails[0].get("email")
                status = StatusCode.SUCCESS.response()
                status["content"]["detail"] = {
                    "provider": "github",
                    "provider_id": str(user_info["id"]),
                    "email": email,
                    "name": user_info.get("name") or user_info.get("login", ""),
                    "avatar_url": user_info.get("avatar_url", ""),
                }
                return status

            status = StatusCode.BAD_REQUEST.response()
            status["content"]["detail"] = f"Unsupported provider: {provider}"
            return status
