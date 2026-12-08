from pydantic import BaseModel


class MeOut(BaseModel):
    id: str
    name: str
    email: str
    roles: list[str]
    isSuperAdmin: bool
    isAdmin: bool
    lastLoginAt: int | None = None


class LogoutResponse(BaseModel):
    logoutUrl: str | None = None
