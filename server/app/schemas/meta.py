from pydantic import BaseModel


class MetaOut(BaseModel):
    orgId: str
    orgName: str
    projectId: str
    projectName: str
    ownerOrgId: str
    issuer: str
    clientId: str
    fullAdmin: bool
    adminRoles: list[str]
    superAdminRole: str
    schoolAdminRole: str
    grantedRoleKeys: list[str]
    botCanReadProject: bool
    botCanWriteGrant: bool | None = None


class StatusOut(BaseModel):
    ok: bool
    message: str
    grantedRoleKeys: list[str] = []
