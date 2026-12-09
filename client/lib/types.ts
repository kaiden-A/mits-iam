export type Me = {
  id: string;
  name: string;
  email: string;
  roles: string[];
  isSuperAdmin: boolean;
  isAdmin: boolean;
  lastLoginAt: number | null;
};

export type LogoutResponse = { logoutUrl: string | null };

export type AppAccess = {
  appId: string;
  appName: string;
  allowedRoleKeys: string[];
  matchedRoleKeys: string[];
  hasAccess: boolean;
  isConsole: boolean;
};

export type User = {
  id: string;
  username: string;
  loginName: string;
  displayName: string;
  email: string;
  state: string;
  roles: string[];
  apps: AppAccess[];
  createdAt: number | null;
};

export type UserList = {
  users: User[];
  total: number;
  offset: number;
  limit: number;
};

export type UserCreate = {
  name: string;
  email: string;
  roles: string[];
};

export type UserRolesOut = {
  userId: string;
  roles: string[];
  apps: AppAccess[];
};

export type ActionOut = { ok: boolean; message: string | null };

export type Role = {
  key: string;
  displayName: string;
  group: string;
  description: string;
  isGranted: boolean;
  assignedUsers: number;
  apps: string[];
  createdAt: number | null;
};

export type RoleList = {
  roles: Role[];
  grantedRoleKeys: string[];
  grantWarning: string | null;
};

export type RoleCreateResult = {
  role: Role;
  grantSynced: boolean;
  warning: string | null;
};

export type RoleSyncResult = {
  grantedRoleKeys: string[];
  synced: boolean;
  warning: string | null;
};

export type App = {
  id: string;
  zitadelAppId: string;
  clientId: string;
  name: string;
  slug: string;
  description: string;
  allowedRoleKeys: string[];
  assignableRoleKeys: string[];
  delegatorRoleKeys: string[];
  redirectUris: string[];
  postLogoutRedirectUris: string[];
  status: string;
  isConsole: boolean;
  createdAt: number | null;
  updatedAt: number | null;
};

export type AppList = {
  apps: App[];
  synced: boolean;
  warning: string | null;
};

export type AppCreate = {
  name: string;
  description?: string;
  redirectUris: string[];
  postLogoutRedirectUris: string[];
  allowedRoleKeys: string[];
  assignableRoleKeys: string[];
  delegatorRoleKeys: string[];
};

export type AppSetup = {
  app: App;
  callbackUrl: string;
  postLogoutUrl: string;
  roleClaim: string;
  allowedRoles: string[];
  assignableRoles: string[];
  delegatorRoles: string[];
  env: string;
  notes: string[];
};

export type AuditEvent = {
  id: string;
  actorName: string;
  actorEmail: string;
  action: string;
  targetType: string;
  targetId: string;
  targetName: string;
  meta: Record<string, unknown>;
  createdAt: number;
};

export type AuditList = {
  events: AuditEvent[];
  total: number;
  offset: number;
  limit: number;
};

export type Meta = {
  orgId: string;
  orgName: string;
  projectId: string;
  projectName: string;
  ownerOrgId: string;
  issuer: string;
  clientId: string;
  fullAdmin: boolean;
  adminRoles: string[];
  superAdminRole: string;
  schoolAdminRole: string;
  grantedRoleKeys: string[];
  botCanReadProject: boolean;
  botCanWriteGrant: boolean | null;
};

export type Status = {
  ok: boolean;
  message: string;
  grantedRoleKeys: string[];
};
