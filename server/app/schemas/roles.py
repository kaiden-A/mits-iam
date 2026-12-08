from pydantic import BaseModel, Field


class RolePublic(BaseModel):
    key: str
    displayName: str
    group: str
    description: str
    isGranted: bool
    assignedUsers: int
    apps: list[str]
    createdAt: int | None = None


class RoleListOut(BaseModel):
    roles: list[RolePublic]
    grantedRoleKeys: list[str]
    grantWarning: str | None = None


class RoleCreate(BaseModel):
    key: str = Field(min_length=2, max_length=64)
    displayName: str = Field(min_length=1, max_length=120)
    group: str = Field(default="", max_length=120)
    description: str = Field(default="", max_length=400)


class RoleCreateOut(BaseModel):
    role: RolePublic
    grantSynced: bool
    warning: str | None = None


class RoleSyncOut(BaseModel):
    grantedRoleKeys: list[str]
    synced: bool
    warning: str | None = None
