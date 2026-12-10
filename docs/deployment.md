# Deployment

Follows the Atlas `deploy-shape` pattern: the FastAPI API runs on Cloud Run
from `server/Dockerfile`; the Next client runs on Vercel in `sin1`; `/api/*` is
a rewrite to the API; migrations are a deliberate manual step.

| Piece | Where |
|---|---|
| API | Cloud Run `<APP_NAME>` in `asia-southeast1` |
| Image | Docker Hub `$DOCKERHUB_USERNAME/<APP_NAME>`, tag `sha-<short-commit>` |
| Client | Vercel `sin1` (`client/vercel.json`), `API_ORIGIN` set to the Cloud Run URL |
| Database | Neon Postgres, schema `mits_iam` |
| CD | `.github/workflows/cd.yml` — push `main` + `server/**`, digest deploy |

There is no CI workflow. Run `npm run lint`, `npm run typecheck`, `npm run test`,
and `npm run build` locally before merging; a green deploy does not prove the
code is correct.

CD never runs Alembic. Run migrations yourself against the target database:

```bash
npm run db:upgrade
```

## GitHub settings

Settings → Secrets and variables → Actions:

| Kind | Name | Value |
|---|---|---|
| Variable | `APP_NAME` | Cloud Run service name, e.g. `mits-iam-server` |
| Secret | `DOCKERHUB_USERNAME` | Docker Hub account |
| Secret | `DOCKERHUB_TOKEN` | Docker Hub access token (read/write) |
| Secret | `GCP_SA_KEY` | service-account JSON key |

The deploy region is hardcoded to `asia-southeast1` in `cd.yml`; `GCP_REGION`
is not read as a repository variable.

The deployer service account needs `roles/run.admin` and
`roles/iam.serviceAccountUser` (to deploy as the Cloud Run runtime service
account). The GCP project is read from the key; it is not a repository variable.

## One-time setup

1. Create the Neon database and the runtime service account.
2. Create the Cloud Run service in the Console (Create service → deploy the
   `us-docker.pkg.dev/cloudrun/container/hello` placeholder, allow
   unauthenticated). Set its environment from `server/.env.example` with
   production values:

   ```text
   ENVIRONMENT=production
   LOG_LEVEL=INFO
   DATABASE_URL=<neon-pooler-url>
   DB_SCHEMA=mits_iam
   APP_SECRET=<random-48-byte-base64>
   APP_URL=https://<console-domain>
   WEB_ORIGIN=https://<console-domain>
   SESSION_COOKIE_NAME=iam_session
   SESSION_TTL_HOURS=12
   COOKIE_SECURE=true
   ZITADEL_ISSUER=https://<instance>.zitadel.cloud
   ZITADEL_CLIENT_ID=<public-pkce-client-id>
   ZITADEL_ORG_ID=<mitsai-org-id>
   ZITADEL_PROJECT_ID=<shared-project-id>
   ZITADEL_OWNER_ORG_ID=<project-owner-org-id>
   ZITADEL_REDIRECT_URI=https://<console-domain>/api/auth/callback
   ZITADEL_POST_LOGOUT_URI=https://<console-domain>/login
   ZITADEL_BOT_TOKEN=<machine-user-pat>
   ZITADEL_UI_LOCALE=en
   ZITADEL_ADMIN_ROLES=super_admin,admin_sekolah
   ZITADEL_SUPER_ADMIN_ROLE=super_admin
   ZITADEL_SCHOOL_ADMIN_ROLE=admin_sekolah
   ZITADEL_PROJECT_ADMIN=true
   ZITADEL_GRANT_WRITE=false
   TEACHER_ROLES=guru_biasa,guru_displin
   APP_TIMEZONE=Asia/Kuala_Lumpur
   CORS_ORIGINS=
   ```

   `--allow-unauthenticated` is required: Cloud Run is reached through the
   Vercel rewrite, and authorization is Zitadel + server sessions, not Cloud
   Run IAM. `CORS_ORIGINS` stays empty because the browser only talks to the
   Next origin.

3. Run `npm run db:upgrade` against Neon. Do this before the first deploy that
   needs the schema.
4. In Zitadel, add the console callback
   `https://<console-domain>/api/auth/callback` and the post-logout URI
   `https://<console-domain>/login` to the public PKCE app.
5. In Vercel, set `API_ORIGIN=https://<cloud-run-url>` in the production
   environment. `next.config.ts` reads it when the rewrites are built, so
   changing it needs a redeploy.
6. Push to `main`, or run **CD** from the Actions tab with
   `workflow_dispatch`.

The workflow only fires on `server/**` and `.github/workflows/cd.yml` changes.
Client-only changes need `workflow_dispatch`.

## Local Docker

```bash
docker build -t mits-iam-api ./server
docker run --rm -p 8080:8080 --env-file server/.env -e PORT=8080 mits-iam-api
curl http://localhost:8080/api/health
```

The build context is `./server`, not the repo root. `.env` is excluded from the
image by `server/.dockerignore` and injected at run time.

## Deploy rules

- Images are tagged `sha-<short-commit>`; there is no `:latest`.
- Cloud Run deploys `image@sha256:...` from `build-push-action`, never the tag.
  Cloud Run pulls Docker Hub through `mirror.gcr.io`, which can lag a fresh tag.
- The API listens on `0.0.0.0:${PORT}` as a non-root user.
- `--proxy-headers --forwarded-allow-ips=*` is set so the login audit event
  records the real client IP, not the Cloud Run proxy.
- Deploys never run migrations.
- Only one deploy runs at a time per ref (`cancel-in-progress: false`).

## Verify after deploy

```bash
curl -f https://<cloud-run-url>/api/health
curl -f https://<cloud-run-url>/api/health/db
```

Then in the browser: sign in with Zitadel, load Pengguna, open one user, sign
out. Confirm the session cookie is `iam_session`, `Secure`, and `HttpOnly`.

`iam_session` is correct for Vercel. Only Firebase Hosting strips cookies other
than `__session` on Cloud Run rewrites; if the client ever moves there, set
`SESSION_COOKIE_NAME=__session` too.

## Rollback

```bash
gcloud run revisions list --service <APP_NAME> --region asia-southeast1
gcloud run services update-traffic <APP_NAME> \
  --region asia-southeast1 \
  --to-revisions <REVISION>=100
```

Or re-run CD from an earlier commit; the image tag and digest in the run
summary identify exactly what was live.
