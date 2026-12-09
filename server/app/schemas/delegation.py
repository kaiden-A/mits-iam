from pydantic import BaseModel, Field


class DelegationMe(BaseModel):
    userId: str
    displayName: str
    email: str
    roles: list[str]
    appId: str
    appName: str
    canAssign: list[str] = Field(default_factory=list)
    canRevoke: list[str] = Field(default_factory=list)


class DelegatedUser(BaseModel):
    id: str
    displayName: str
    email: str
    state: str = ""
    roles: list[str] = Field(default_factory=list)


class DelegatedUserList(BaseModel):
    users: list[DelegatedUser]
    total: int
    offset: int
    limit: int


class RoleChangeOut(BaseModel):
    userId: str
    displayName: str
    role: str
    assigned: bool
    changed: bool
    roles: list[str] = Field(default_factory=list)
