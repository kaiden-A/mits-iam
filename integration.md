# Integrating a child application with MITS IAM

This guide is for any application in the MITS project that needs to **read staff
data or change someone's role** — the warden report system is the first one.

Read the rule in the next section before writing any code. Everything else is
detail.

---

## The one rule

> **Only MITS IAM writes roles to Zitadel.**

A child application must never hold a Zitadel token, never call the Zitadel
management API, and never send IAM a full role list.

Why:

1. **Role writes replace, not merge.** `UpdateAuthorization` in the Zitadel API
   takes the complete list of role keys for a user. If the warden system and the
   IAM console both write that list, whichever saves last silently deletes the
   other's change. Nobody sees an error; a teacher just stops being a warden a
   week later.

2. **A Zitadel token cannot be scoped.** A machine token that can assign one
   role can also reset passwords, deactivate accounts, and grant `super_admin`.
   The restriction would live in your app's code, not in a security boundary.

3. **IAM's audit log goes blind.** Direct writes never reach `Aktiviti`, so an
   admin sees a role change they did not make and cannot find out who did.

IAM gives you a narrow, audited API instead. It performs named operations —
"add `warden` to this user", "remove `warden` from this user" — so your app
cannot accidentally erase a role it has never heard of.

---

## How it works

```
Warden app                      MITS IAM                     Zitadel
    │                              │                            │
    ├─ user logs in via OIDC ──────┼───────────────────────────►│
    │◄──────────── access token ───┼────────────────────────────┤
    │                              │                            │
    ├─ GET /api/delegated/me ─────►│                            │
    │                              ├─ verify token signature ──►│
    │                              ├─ read live roles ─────────►│
    │◄──── { canAssign: [...] } ───┤                            │
    │                              │                            │
    ├─ POST .../roles/warden ─────►│                            │
    │                              ├─ check config + role ─────►│
    │                              ├─ add "warden" (additive) ─►│
    │                              ├─ write audit event          │
    │◄──── { roles, assigned } ────┤                            │
```

IAM identifies **both** sides of the call:

- **Who is calling** — from the verified access token (`sub`).
- **Which app is calling** — from the token's `azp` claim, matched against
  `registered_apps.client_id`. The app never sends its own id, because a caller
  could claim to be any app.

Then it checks the caller's *live* roles against the app's configuration. A
revoked ketua warden loses the ability within about 30 seconds, not when their
token expires.

---

## Prerequisites

Your application needs three things before any of this works.

### 1. It is a registered application

It must already appear under **Aplikasi** in the IAM console. If you created it
there, or if IAM picked it up from Zitadel, you have a `client_id`.

### 2. It logs in with MITS Account

The delegated API accepts a **user access token** — the JWT your app receives
when a user signs in with MITS Account. There is no application password and no
service account.

Your OIDC configuration:

| Setting | Value |
|---|---|
| Issuer | `ZITADEL_ISSUER` from **Persediaan pembangun** |
| Client ID | `ZITADEL_CLIENT_ID` from **Persediaan pembangun** |
| Redirect URI | `ZITADEL_REDIRECT_URI` from **Persediaan pembangun** |
| Response type | `code` (with PKCE) |
| Scope | `openid profile email` + `urn:zitadel:iam:org:id:<org id>` |

The org scope is not optional. Without it Zitadel shows the project owner's
login page and MITS users are not found.

Roles arrive in the token under:

```
urn:zitadel:iam:org:project:roles
```

Use them to decide **who may enter your app**. Use IAM's `/me` endpoint to
decide **what the app may do**. Do not hardcode role keys in your source code.

### 3. Every actor is a real MITS Account user

IAM cannot delegate on behalf of an account that only exists in your app. If a
ketua warden is not in the IAM directory, the call fails with `401`.

Your app also **cannot create users**. If someone is missing, an admin creates
them in the IAM console first. That is deliberate: teacher accounts belong to
the school's directory, not to a reporting tool.

---

## Configure the delegation (IAM admin)

In **Aplikasi → [your app] → Jawatan**, three lists:

| Field | Question it answers | Example |
|---|---|---|
| **Jawatan yang diterima** | Who may open the app at all? | `warden`, `ketua_warden` |
| **Jawatan yang boleh diberikan** | What may the app grant or revoke? | `warden` |
| **Hanya pemegang jawatan ini boleh mengurus** | Who inside the app may press the button? | `ketua_warden` |

Leave the last two empty for an ordinary application that only needs login.
Both lists must be filled or both empty — a partial config is rejected when you
save.

Rules IAM enforces regardless of what you configure:

- `super_admin` and `admin_sekolah` can never be in **Jawatan yang boleh diberikan**.
- A role cannot appear in both lists. A ketua warden can never mint another
  ketua warden.
- Every role key must already exist **and be granted to the MITSAI project**. If
  you see *"Jawatan belum tersedia: …"*, the role exists but is not in the project
  grant yet — an ORG_OWNER has to add it. IAM cannot do it with the current bot
  permissions.

Changing any of these takes effect immediately. No deploy, no token refresh.

---

## The API

Base URL: `IAM_API_URL` from **Persediaan pembangun**, which is
`https://<console host>/api/delegated`. Locally that is
`http://localhost:3000/api/delegated`; FastAPI itself listens on
`http://localhost:8000/api/delegated`.

Every request needs the user's access token:

```http
Authorization: Bearer eyJhbGciOiJSUzI1NiIs...
```

There is no cookie support and no API key. A browser session on the console
cannot drive these endpoints, and a user token cannot drive the console.

Call IAM **from your server**, not from the browser. It keeps the token out of
JavaScript and avoids CORS entirely.

---

### `GET /me`

What the calling user is allowed to do from inside this application. Call this
on page load and render your UI from the answer.

```http
GET /api/delegated/me
Authorization: Bearer <token>
```

```json
{
  "userId": "298374629834762",
  "displayName": "Aisyah binti Rahman",
  "email": "aisyah@mitsai.edu.my",
  "roles": ["guru_biasa", "ketua_warden"],
  "appId": "6f1c...",
  "appName": "Sistem Laporan Warden",
  "canAssign": ["warden"],
  "canRevoke": ["warden"]
}
```

- `canAssign` / `canRevoke` are `[]` for a normal user — hide the buttons.
- Either list is `[]` when delegation is not configured for your app. This is
  the expected state, **not** an error, so do not treat it as a failure.
- Never hardcode `"warden"` in your app. Read it from here.

---

### `GET /users`

Search staff who may receive one of your app's roles.

```http
GET /api/delegated/users?q=aisyah&offset=0&limit=25
Authorization: Bearer <token>
```

```json
{
  "users": [
    {
      "id": "298374629834762",
      "displayName": "Aisyah binti Rahman",
      "email": "aisyah@mitsai.edu.my",
      "state": "USER_STATE_ACTIVE",
      "roles": ["guru_biasa"]
    }
  ],
  "total": 1,
  "offset": 0,
  "limit": 25
}
```

- `q` matches e-mail (contains `@`) or display name.
- Only staff holding a teaching role, or a role that may manage this app, are
  returned. An empty list here usually means your delegation config is wrong.
- `total` counts **after** the role filter, so pagination is consistent.
- `roles` is what the person holds *now*. Use it to show "sudah warden" and to
  decide between assign and revoke.
- This endpoint requires the delegator role. A non-delegator gets `403`.

---

### `POST /users/{userId}/roles/{roleKey}` — grant

```http
POST /api/delegated/users/298374629834762/roles/warden
Authorization: Bearer <token>
```

```json
{
  "userId": "298374629834762",
  "displayName": "Aisyah binti Rahman",
  "role": "warden",
  "assigned": true,
  "changed": true,
  "roles": ["guru_biasa", "warden"]
}
```

### `DELETE /users/{userId}/roles/{roleKey}` — revoke

Same shape. `assigned` becomes `false`.

Both are **idempotent**. Granting a role the user already has returns `200` with
`changed: false` — not `409`, not an error. Retrying a failed request is always
safe.

Both are **additive**. `POST` adds one role and leaves every other role exactly
as it was. There is no "set the roles" endpoint, on purpose.

---

## Errors

Every failure returns `{"error": "..."}` with a Malay message you can show to
the user as-is.

| Status | Meaning | What your app should do |
|---|---|---|
| `401` | Missing, expired, malformed, or wrong-issuer token; user not in the directory; machine token | Send the user through login again |
| `403` | Caller lacks the delegator role; app is not allowed to manage that role; target is not eligible staff | Show the message. Do not retry |
| `404` | User not found | Refresh your list |
| `422` | Bad input | Fix the request |
| `502` | Zitadel unreachable | Retry later |

Common `403` messages and what they actually mean:

| Message | Cause |
|---|---|
| `Aplikasi ini tidak dibenarkan mengurus jawatan.` | Both delegation lists are empty in the console |
| `Anda tidak mempunyai jawatan untuk mengurus jawatan pengguna.` | Caller is not in **Hanya pemegang jawatan ini boleh mengurus** |
| `Aplikasi ini tidak dibenarkan mengurus jawatan itu.` | The role is not in **Jawatan yang boleh diberikan** |
| `Jawatan pentadbir tidak boleh diurus melalui aplikasi.` | Attempted `super_admin` / `admin_sekolah` |
| `Pengguna itu bukan kakitangan yang layak.` | Target has no teaching role |

---

## Reference client

A small, dependency-free wrapper. Works in any server runtime.

```ts
// lib/iam.ts
const IAM_API_URL = process.env.IAM_API_URL!.replace(/\/$/, "");

export class IamError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function iam<T>(
  accessToken: string,
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${IAM_API_URL}${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${accessToken}`,
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { error?: string };
    throw new IamError(response.status, body.error ?? `IAM ${response.status}`);
  }
  return (await response.json()) as T;
}

export type DelegationMe = {
  userId: string;
  displayName: string;
  email: string;
  roles: string[];
  canAssign: string[];
  canRevoke: string[];
};

export type DelegatedUser = {
  id: string;
  displayName: string;
  email: string;
  state: string;
  roles: string[];
};

export const iamApi = {
  me: (token: string) => iam<DelegationMe>(token, "/me"),

  searchUsers: (token: string, q: string, offset = 0, limit = 25) =>
    iam<{ users: DelegatedUser[]; total: number }>(
      token,
      `/users?q=${encodeURIComponent(q)}&offset=${offset}&limit=${limit}`,
    ),

  assign: (token: string, userId: string, role: string) =>
    iam<{ roles: string[]; changed: boolean }>(
      token,
      `/users/${encodeURIComponent(userId)}/roles/${encodeURIComponent(role)}`,
      { method: "POST" },
    ),

  revoke: (token: string, userId: string, role: string) =>
    iam<{ roles: string[]; changed: boolean }>(
      token,
      `/users/${encodeURIComponent(userId)}/roles/${encodeURIComponent(role)}`,
      { method: "DELETE" },
    ),
};
```

Usage in a server action:

```ts
const me = await iamApi.me(accessToken);
const role = me.canAssign[0];
if (!role) throw new Error("Anda tidak dibenarkan mengurus jawatan.");

await iamApi.assign(accessToken, userId, role);
revalidatePath("/warden");
```

If your app is not on Next.js, keep the same shape: one `fetch` wrapper, the
token from your own session, and the three calls.

---

## Testing checklist

Before you call it done:

- [ ] A ketua warden sees the "Jadikan Warden" button; a normal teacher does not.
- [ ] Appointment works and the person can log into your app with the new role.
- [ ] Revoking works, and the person loses access on their next login.
- [ ] Appointing twice returns `200` with `changed: false` — not an error.
- [ ] Appointing a role that is **not** in `canAssign` returns `403` (try it with
      curl; do not add the button).
- [ ] A ketua warden still holding an old token loses the button after you remove
      their role in the console (allow ~30 seconds).
- [ ] The action appears in IAM **Aktiviti** with the ketua warden's own name and
      `"via": "delegated"` in the metadata.
- [ ] Calling an endpoint with an expired token returns `401` and your app sends
      the user back through login.

Useful manual check:

```http
GET /api/delegated/me HTTP/1.1
Host: localhost:8000
Authorization: Bearer <paste a real access token>
```

On Windows, use `curl.exe`, not `curl` (PowerShell aliases it to
`Invoke-WebRequest`).

---

## What not to do

| Don't | Why |
|---|---|
| Put a Zitadel bot token or PAT in the child app | It can do far more than assign one role, and IAM's audit log will not see it |
| Call `Zitadel`'s management API directly | Same lost-update problem as above |
| Send `PUT /api/users/{id}/roles` from the child app | That is the console's replace-the-whole-list endpoint, session-cookie only |
| Add your own `X-App-Id` header | IAM identifies you from the token; a header is spoofable |
| Hardcode `"warden"` | Read `canAssign` from `/me` so a config change needs no deploy |
| Cache tokens in a database | They are per-user and short-lived; a revoked delegator must lose the power |
| Treat `canAssign: []` as a crash | It means delegation is not configured for your app |

---

## Unrelated but nearby

This API is about **role** delegation. If your app needs other staff data
(e-mail, class, subject), that is not here yet — ask for a field rather than
calling Zitadel yourself. Adding one read field to `DelegatedUser` is a small
change; a second writer to Zitadel is not.
