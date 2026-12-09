from pydantic import BaseModel, Field


class AppPublic(BaseModel):
    id: str
    zitadelAppId: str
    clientId: str
    name: str
    slug: str
    description: str
    allowedRoleKeys: list[str]
    assignableRoleKeys: list[str] = Field(default_factory=list)
    delegatorRoleKeys: list[str] = Field(default_factory=list)
    redirectUris: list[str]
    postLogoutRedirectUris: list[str]
    status: str
    isConsole: bool
    createdAt: int | None = None
    updatedAt: int | None = None


class AppListOut(BaseModel):
    apps: list[AppPublic]
    synced: bool = True
    warning: str | None = None


class AppCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=400)
    redirectUris: list[str] = Field(min_length=1)
    postLogoutRedirectUris: list[str] = Field(default_factory=list)
    allowedRoleKeys: list[str] = Field(default_factory=list)
    assignableRoleKeys: list[str] = Field(default_factory=list)
    delegatorRoleKeys: list[str] = Field(default_factory=list)


class AppUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=400)
    allowedRoleKeys: list[str] | None = None
    assignableRoleKeys: list[str] | None = None
    delegatorRoleKeys: list[str] | None = None


class AppSetup(BaseModel):
    app: AppPublic
    callbackUrl: str
    postLogoutUrl: str
    roleClaim: str
    allowedRoles: list[str]
    assignableRoles: list[str] = Field(default_factory=list)
    delegatorRoles: list[str] = Field(default_factory=list)
    env: str
    notes: list[str]
