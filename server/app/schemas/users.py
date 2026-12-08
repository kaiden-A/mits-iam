from pydantic import BaseModel, EmailStr, Field


class AppAccess(BaseModel):
    appId: str
    appName: str
    allowedRoleKeys: list[str]
    matchedRoleKeys: list[str]
    hasAccess: bool
    isConsole: bool = False


class UserPublic(BaseModel):
    id: str
    username: str
    loginName: str
    displayName: str
    email: str
    state: str
    roles: list[str]
    apps: list[AppAccess]
    createdAt: int | None = None


class UserListOut(BaseModel):
    users: list[UserPublic]
    total: int
    offset: int
    limit: int


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    roles: list[str] = Field(default_factory=list)


class UserRolesIn(BaseModel):
    roles: list[str] = Field(default_factory=list)


class UserRolesOut(BaseModel):
    userId: str
    roles: list[str]
    apps: list[AppAccess]


class ActionOut(BaseModel):
    ok: bool = True
    message: str | None = None
