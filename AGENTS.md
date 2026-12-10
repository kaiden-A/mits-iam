# MITSAI IAM — operating rules

Zitadel-backed IAM console for MITSAI. Users, roles, and role assignments are
canonical in Zitadel. The local database only holds the console's session
users, registered-app metadata, the role catalog cache, and the audit log.

## Commands

```bash
npm run start                 # install root, client, and server deps
npm run dev                   # api :8000, web :3000
npm run db:upgrade            # alembic upgrade head (Neon)
npm run test                  # FastAPI tests
npm run lint                  # ruff + eslint
npm run typecheck             # pyright + tsc
npm run build                 # Next production build
```

## Invariants

- `client/` is Next.js 16 App Router. `/api/*` is always a rewrite to FastAPI;
  there is no `client/app/api/` route handler.
- `client/proxy.ts` is the route guard. It checks only that `iam_session` exists;
  real authorization is in FastAPI.
- `server/` is FastAPI + Pydantic v2 + sync SQLAlchemy 2 + pg8000.
- Every table is in the `mits_iam` schema. Never rely on `search_path`.
- Sessions are server-side rows. The cookie carries a random token; the DB
  stores only its sha256 hash. HttpOnly, SameSite=Lax, `secure` per config.
- Zitadel is the identity source. The console never stores passwords.
- The console logs in as a public PKCE client. The bot PAT is server-side only.
- `super_admin` sees every section, creates roles/apps, and changes grants.
  `admin_sekolah` sees only Dashboard, Pengguna, Jawatan, and Tetapan; Aplikasi
  and Aktiviti are super-admin-only in both the navigation and the API.
  `admin_sekolah` can manage users and assignments but cannot assign the
  `super_admin` role. Admin user responses omit app access details; only
  `super_admin` sees them. `guru_biasa` has no console access.
- Admin authorization is re-checked against Zitadel, not trusted from the login
  token alone.
- Only IAM writes roles to Zitadel. Child applications go through
  `/api/delegated` and never hold a Zitadel token of their own: role writes
  replace the full list, so two independent writers silently drop each other's
  changes. `integration.md` is the contract; keep it in step with the endpoints.
- Delegated permission is config, not code. `assignable_role_keys` is what an
  app may grant, `delegator_role_keys` is who inside it may grant. `super_admin`
  and `admin_sekolah` are blocked in code and can never be assignable, and a
  delegator role can never be granted through the delegation.
- `/api/delegated` accepts `Authorization: Bearer <user JWT>` only. The
  `iam_session` cookie is ignored there, and a user token is rejected by the
  console endpoints.
- Do not treat the project grant as automatic: adding a project role is not
  enough. It must be in the grant to MITSAI. If the bot lacks
  `project.grant.write`, surface a clear warning; do not pretend it worked.
- API timestamps are integer milliseconds. DB columns are snake_case; Pydantic
  fields are camelCase.
- `server/.env` is never committed. `server/.env.example` documents every key.

## Deploy

- API: Cloud Run `<APP_NAME>` in `asia-southeast1`, image from
  `server/Dockerfile` (build context `./server`). Client: Vercel `sin1`
  (`client/vercel.json`) with `API_ORIGIN` set to the Cloud Run URL. Keep the
  Neon database in the same region.
- CD is `.github/workflows/cd.yml`: push `main` + `server/**`, or
  `workflow_dispatch`. It deploys by digest, never by tag, and never runs
  migrations. Run `npm run db:upgrade` manually. The workflow is pinned to
  `main`; renaming the branch breaks it.
- CI is not configured. Run `npm run lint`, `npm run typecheck`, `npm run test`,
  and `npm run build` locally before merging.
- `COOKIE_SECURE=true` in production. `iam_session` is correct for Vercel;
  Firebase Hosting strips anything except `__session`.
- One-time setup, env vars, and rollback: `docs/deployment.md`.

## Zitadel setup facts

- Project: `MITSAI Internal APPs` (`390878469954756985`), owned by org
  `390878340719927673` and granted to MITSAI org `390878491026937353`.
- Current granted roles: `super_admin`, `admin_sekolah`, `guru_biasa`,
  `guru_displin`.
- The bot still cannot update the grant (`project.grant.write` returns 403).
  Adding it as Project Grant Owner did not attach. It needs `ORG_OWNER` in the
  owner org before new roles can be mirrored to the grant automatically.
- Console OIDC client: the public PKCE `Mits IAM` app in the project. Its client
  id is in `server/.env`.
- The bot PAT is an ORG_OWNER of MITSAI and a project member of the owner
  project. It can create roles but not change the project grant yet.
- The OIDC login is scoped to MITSAI (`urn:zitadel:iam:org:id:...`). Without
  the org scope, Zitadel defaults the hosted login to the project owner's org
  and MITSAI users are not found.
