# Kế hoạch triển khai: PostgreSQL + CRUD Users + OAuth

## Bối cảnh

Project `toolify-be` là một FastAPI template đã hỗ trợ multi-database (MongoDB, PostgreSQL, MySQL, MSSQL). Hiện tại:
- **PostgreSQL driver** (`asyncpg`) đã có sẵn trong `requirements.txt`
- **User module** đã tồn tại với CRUD cơ bản (register, delete, get, update)
- **Auth module** sử dụng JWT token (username/password)
- Config YAML đã có sẵn connection settings cho PostgreSQL

**Mục tiêu**: Chuyển sang PostgreSQL làm primary database, hoàn thiện CRUD Users API, và tích hợp OAuth (Google, GitHub).

---

## Skills được chọn

Dựa trên Skill Navigator và phân tích yêu cầu, các skills phù hợp nhất:

| Skill | Mục đích | Lý do chọn |
|-------|----------|------------|
| `@postgresql` | Schema design, data types, indexing | Best practices cho PostgreSQL: `BIGINT GENERATED ALWAYS AS IDENTITY`, `TIMESTAMPTZ`, indexing strategies |
| `@fastapi-router-py` | Cấu trúc router chuẩn | Pattern authentication, response models, HTTP status codes cho FastAPI |
| `@api-patterns` | Thiết kế API RESTful | Response format chuẩn, versioning, auth pattern selection |
| `@database-design` | Thiết kế database schema | Schema design principles, migration strategy |
| `@backend-architect` | Kiến trúc backend | Scalable API design, service layer patterns |

### Skills bổ trợ (dùng khi cần)

| Skill | Khi nào dùng |
|-------|-------------|
| `@security-auditor` | Review bảo mật OAuth flow |
| `@tdd-workflow` | Viết tests cho APIs |
| `@docker-expert` | Update Docker config nếu cần |

---

## Proposed Changes

### Phase 1: Chuyển PostgreSQL làm Primary Database

#### [MODIFY] [config.yaml](file:///c:/Source/toolify-be/app/configs/config.yaml)
- Thay đổi `db_type: "mongodb"` → `db_type: "postgresql"`
- Thay đổi `enabled_backends: "mongodb"` → `enabled_backends: "postgresql"`
- Giữ lại cấu hình MongoDB cho tương thích ngược

#### [MODIFY] [.env.development](file:///c:/Source/toolify-be/.env.development)
- Update `DB_TYPE=postgresql`
- Update `ENABLED_BACKENDS=postgresql`

---

### Phase 2: Giữ nguyên Users Schema

> [!NOTE]
> Giữ nguyên schema hiện tại của `UserPg` trong `models.py` — `username VARCHAR(255) PRIMARY KEY`, cùng các cột `user_group`, `email`, `hashed_password`, `auth_provider`, `provider_id`, `avatar_url`. Không thay đổi DDL.

---

### Phase 3: Hoàn thiện CRUD Users API

> [!IMPORTANT]
> Áp dụng pattern từ `@fastapi-router-py` và `@api-patterns`: Pydantic response models, proper HTTP status codes, consistent error format.

#### [MODIFY] [schemas.py](file:///c:/Source/toolify-be/app/modules/user/v1/schemas.py)

Thêm đầy đủ Pydantic schemas:

```python
class UserRegister(BaseModel):
    username: str
    email: str
    password: str
    user_group: str = "user"

class UserUpdate(BaseModel):
    email: Optional[str] = None
    user_group: Optional[str] = None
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
```

#### [MODIFY] [base_service.py](file:///c:/Source/toolify-be/app/modules/user/base_service.py)

- ~~Fix bug typo `hashed_pasword` → `hashed_password`~~ ✅ (đã fix)
- Thêm method `change_password()`
- Cải thiện `get_users()` với pagination support
- Đảm bảo loại bỏ `hashed_password` khỏi response

#### [MODIFY] [routers.py](file:///c:/Source/toolify-be/app/modules/user/v1/routers.py)

Hoàn thiện router với đầy đủ CRUD endpoints:

| Method | Endpoint | Mô tả | Auth |
|--------|----------|-------|------|
| `POST` | `/users/register` | Đăng ký user mới | Open |
| `GET` | `/users` | Danh sách users (pagination) | Superuser |
| `GET` | `/users/{username}` | Chi tiết user | Authenticated |
| `PUT` | `/users/{username}` | Cập nhật thông tin | Authenticated (own) |
| `DELETE` | `/users/{username}` | Xoá user | Superuser |
| `POST` | `/users/{username}/change-password` | Đổi mật khẩu | Authenticated (own) |
| `GET` | `/users/me` | Thông tin user hiện tại | Authenticated |

**Thay đổi so với hiện tại:**
- Bỏ `/{backend}/` path prefix — focus PostgreSQL only
- Thêm `GET /users/me`
- Thêm `POST /change-password`
- Fix `get_users` endpoint (đang bị incomplete ở line 56)

---

### Phase 4: Tích hợp OAuth (Google, GitHub)

> [!WARNING]
> Cần cung cấp OAuth Client ID/Secret cho Google và GitHub. Bạn cần tạo OAuth App trên [Google Console](https://console.cloud.google.com/) và [GitHub Settings](https://github.com/settings/developers).

#### [NEW] [oauth.py](file:///c:/Source/toolify-be/app/modules/auth/oauth.py)

OAuth service xử lý flow:

```
User → /auth/oauth/{provider}/login → Redirect to Provider
Provider → /auth/oauth/{provider}/callback → Exchange code → Create/Login User → Return JWT
```

**Hỗ trợ providers:**
- **Google**: OAuth 2.0 Authorization Code Flow
- **GitHub**: OAuth 2.0 Authorization Code Flow

**Flow chi tiết:**
1. Frontend gọi `GET /auth/oauth/google/login` → nhận redirect URL
2. User login trên Google → redirect về `GET /auth/oauth/google/callback?code=...`
3. Backend exchange `code` → `access_token` → fetch user info
4. Tìm/tạo user trong DB (by `auth_provider` + `provider_id`)
5. Tạo JWT token → return cho frontend

#### [NEW] [oauth_schemas.py](file:///c:/Source/toolify-be/app/modules/auth/v1/oauth_schemas.py)

```python
class OAuthLoginURL(BaseModel):
    url: str
    provider: str

class OAuthCallback(BaseModel):
    access_token: str
    token_type: str = "bearer"
    is_new_user: bool
    user: UserResponse
```

#### [MODIFY] [config.yaml](file:///c:/Source/toolify-be/app/configs/config.yaml)

Thêm OAuth config:

```yaml
# OAuth Providers
google_client_id: ""
google_client_secret: ""
google_redirect_uri: "http://localhost:8000/api/v1/auth/oauth/google/callback"

github_client_id: ""
github_client_secret: ""
github_redirect_uri: "http://localhost:8000/api/v1/auth/oauth/github/callback"
```

#### [MODIFY] [requirements.txt](file:///c:/Source/toolify-be/requirements.txt)

Thêm dependency:
```
httpx>=0.27.0            # HTTP client cho OAuth API calls (đã có, chỉ cần verify)
```

#### [MODIFY] [routers.py](file:///c:/Source/toolify-be/app/modules/auth/v1/routers.py)

Thêm OAuth endpoints:

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/auth/oauth/{provider}/login` | Redirect URL để login |
| `GET` | `/auth/oauth/{provider}/callback` | Callback từ OAuth provider |

#### [MODIFY] [main.py](file:///c:/Source/toolify-be/app/main.py)

- Đảm bảo router mới được import và register

---

## Open Questions

> [!IMPORTANT]
> **Câu 1: Multi-backend hay PostgreSQL-only?**
> Hiện tại user router dùng `/{backend}/register` pattern (multi-backend). Bạn muốn:
> - **A)** Giữ multi-backend (linh hoạt, nhưng phức tạp)
> - **B)** Chuyển sang PostgreSQL-only (đơn giản, focus)

> [!IMPORTANT]
> **Câu 2: OAuth Providers?**
> Bạn muốn tích hợp những OAuth provider nào?
> - Google  ✅ (mặc định)
> - GitHub  ✅ (mặc định)
> - Cần thêm Facebook, Apple, hoặc provider khác?

> [!IMPORTANT]
> **Câu 3: OAuth — Authorization Code Flow hay chỉ cần Token-based?**
> - **Authorization Code Flow**: Backend xử lý full flow (redirect + callback) — phù hợp cho server-side rendering
> - **Token-based**: Frontend gửi access_token đã có từ provider, backend chỉ verify — phù hợp cho SPA/mobile

---

## Verification Plan

### Automated Tests
```bash
# Chạy existing tests để đảm bảo không breaking
pytest tests/ -v

# Test PostgreSQL connection
curl http://localhost:8000/health

# Test CRUD Users
curl -X POST http://localhost:8000/api/v1/users/register -d '{"username":"test","email":"test@test.com","password":"123456","user_group":"user"}'
curl http://localhost:8000/api/v1/users/test
curl -X PUT http://localhost:8000/api/v1/users/test -d '{"email":"new@test.com"}'
curl -X DELETE http://localhost:8000/api/v1/users/test

# Test OAuth redirect
curl http://localhost:8000/api/v1/auth/oauth/google/login
```

### Manual Verification
- Kiểm tra Swagger UI tại `/docs` — đầy đủ endpoints
- Test OAuth flow end-to-end trên browser
- Verify database schema qua PostgreSQL client
