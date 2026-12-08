# MITSAI IAM — master plan

## Purpose

A small, deliberate control room on top of Zitadel for MITSAI:

- create and manage teachers/admins without sending an invitation email;
- assign global roles such as `guru_biasa`, `guru_displin`, `admin_sekolah`,
  `super_admin`;
- register the internal applications and define which roles each app accepts;
- show the exact setup an application needs to check the Zitadel role claim.

The console is not a replacement for Zitadel Console. Login policy, MFA,
branding, IdPs, SMTP, and advanced project settings stay in Zitadel.

## Identity model

Zitadel orgs:

- Owner/platform org `390878340719927673` owns the project.
- MITSAI org `390878491026937353` has the project grant and the users.

Project `MITSAI Internal APPs` (`390878469954756985`) holds the global role
catalog and all OIDC app clients. The project role assertion is on.

A user's global roles are a role assignment (user grant) on that project. Each
application has a local `allowedRoleKeys` list. An app is accessible when the
user's roles intersect that list. Zitadel issues the roles claim; the app
enforces the subset.

The console itself is a public PKCE OIDC app in the same project, so its ID
token contains the same global roles. `super_admin` gets full console access;
`admin_sekolah` gets Dashboard, Pengguna, Jawatan, and Tetapan only, with
user/assignment management but no ability to grant `super_admin`; Aplikasi and
Aktiviti are super-admin-only. `guru_biasa` is denied.

The authorize request is scoped to MITSAI with
`urn:zitadel:iam:org:id:{ZITADEL_ORG_ID}` (and the resource-owner claim is
checked). Without this scope, Zitadel's hosted login defaults to the project
owner's org, where MITS users such as `Kaiden-A UAT` do not exist.

## Stack

Atlas full-stack app core:

- Next.js 16 App Router in `client/` — Malay admin UI, `/api` rewrite,
  `proxy.ts`, `apiFetch`.
- FastAPI in `server/` — Zitadel OIDC + bot API, server sessions, sync
  SQLAlchemy 2 + pg8000, Alembic.
- Neon Postgres, schema `mits_iam`.
- Deploy shape later: FastAPI on Cloud Run `asia-southeast1`, Next on Vercel
  `sin1`.

## Local data

Zitadel is canonical for users, roles, and assignments. The local DB stores:

- `users`: console admin projection keyed by `zitadel_sub`.
- `sessions`: server-side web sessions (sha256 token only).
- `roles`: a display catalog/cache for project roles and grant state.
- `registered_apps`: Zitadel app id/client id, description, allowed roles,
  redirect URIs, status.
- `audit_events`: who changed what in the console.

## Flows

### Sign in

`/api/auth/login` → Zitadel authorize (PKCE, state, nonce) → callback → verify
ID token → extract `urn:zitadel:iam:org:project:roles` → require
`super_admin` or `admin_sekolah` → create server session → `iam_session`
cookie. Logout revokes the row and navigates to Zitadel `end_session`.

### Add a teacher

Name + email → Zitadel `ImportHumanUser` with no password → Zitadel sends the
initialization email → optional role assignment on the shared project.

### Assign roles

Read the user's user grants for the project; set/update/remove role keys via
the v1 user-grant API. Only keys in the project grant are selectable.

### Register an application

Create a public PKCE OIDC client in `MITSAI Internal APPs` (or adopt existing
clients from the project). Save its allowed roles and metadata locally. Show
the client id, callback URL, `.env` snippet, role claim path, and the
`ALLOWED_ROLES` contract.

### Add a role

`AddProjectRole` in Zitadel + local catalog row + attempt to include the key in
the project grant to MITSAI. The grant update needs `project.grant.write`; if
the bot does not have it, return a warning with the exact manual step. Never
claim the role is assignable until the grant contains it.

## Build order

1. Root + server scaffold, Neon migration, health.
2. Zitadel OIDC login + server sessions + admin guard.
3. Client shell, Malay login, dashboard.
4. Users list/create/detail, role assignment, app access projection.
5. Roles catalog, add/delete, grant warning.
6. Apps sync/create, allowed roles, setup snippet.
7. Audit, tests, local verification.
8. Deploy (Cloud Run + Vercel) when requested.

## Open dependency

The bot can create project roles but cannot update the MITSAI project grant
(403). To make new roles assignable automatically, add the bot as a **Project
Grant Owner** on the MITSAI grant in the owner org, or add new roles to the
grant manually in Zitadel Console. The console surfaces this state.
