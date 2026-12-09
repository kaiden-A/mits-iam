"""Minimal, explicit OIDC client + Zitadel admin API wrapper.

Two identities are used:
- the console's public PKCE client (no secret) for human login;
- the bot PAT (server-only) for Zitadel Management/Project/Application APIs.

The bot token never leaves this process.
"""

from __future__ import annotations

import logging
import secrets
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt

from ..config import Settings
from ..utils import ms_from_zitadel
from .errors import ConflictError, ForbiddenError, InvalidError, NotFoundError, UpstreamError

SCOPE = "openid profile email"
CLOCK_SKEW_SECONDS = 60
ROLE_CLAIM = "urn:zitadel:iam:org:project:roles"
ROLES_CACHE_SECONDS = 30
GRANT_CACHE_SECONDS = 20
AUTH_CACHE_SECONDS = 15

log = logging.getLogger(__name__)


class ZitadelError(RuntimeError):
    pass


@lru_cache(maxsize=8)
def _discovery_cached(issuer: str) -> dict:
    response = httpx.get(f"{issuer.rstrip('/')}/.well-known/openid-configuration", timeout=10.0)
    response.raise_for_status()
    return dict(response.json())


@lru_cache(maxsize=8)
def _jwks_cached(issuer: str) -> dict:
    discovery = _discovery_cached(issuer)
    response = httpx.get(discovery["jwks_uri"], timeout=10.0)
    response.raise_for_status()
    return dict(response.json())


@dataclass
class ZitadelClient:
    issuer: str
    client_id: str
    http: httpx.Client
    bot_token: str
    org_id: str
    project_id: str
    owner_org_id: str
    ui_locale: str = "en"
    dev_mode: bool = True
    jwks: dict | None = None  # test seam: skip fetching the key set
    _discovery: dict | None = field(default=None, init=False, repr=False)
    _roles_cache: dict[str, tuple[float, list[str]]] = field(default_factory=dict, init=False, repr=False)
    _grant_cache: tuple[float, list[str]] | None = field(default=None, init=False, repr=False)
    _auth_cache: tuple[float, list[dict[str, Any]]] | None = field(default=None, init=False, repr=False)

    # ------------------------------------------------------------------ OIDC

    def discovery(self) -> dict:
        if self._discovery is not None:
            return self._discovery
        try:
            self._discovery = _discovery_cached(self.issuer.rstrip("/"))
        except httpx.HTTPError as exc:
            raise ZitadelError("The identity provider could not be reached.") from exc
        return self._discovery

    @property
    def authorize_scope(self) -> str:
        """Scope the hosted login to the MITSAI organization.

        The project is owned by another org and granted to MITSAI. Without the
        org scope, Zitadel's hosted login defaults to the project owner's org,
        where the MITS users do not exist.
        """
        scopes = [SCOPE]
        if self.org_id:
            scopes.append(f"urn:zitadel:iam:org:id:{self.org_id}")
        scopes.append("urn:zitadel:iam:user:resourceowner")
        return " ".join(scopes)

    def authorize_url(
        self,
        *,
        state: str,
        nonce: str,
        code_challenge: str,
        redirect_uri: str,
        login_hint: str | None = None,
        prompt: str | None = None,
    ) -> str:
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "scope": self.authorize_scope,
            "redirect_uri": redirect_uri,
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        if self.ui_locale:
            params["ui_locales"] = self.ui_locale
        if login_hint:
            params["login_hint"] = login_hint
        if prompt:
            params["prompt"] = prompt
        return f"{self.discovery()['authorization_endpoint']}?{urlencode(params)}"

    def exchange_code(self, *, code: str, code_verifier: str, redirect_uri: str) -> dict:
        payload = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": self.client_id,
            "code_verifier": code_verifier,
        }
        try:
            response = self.http.post(self.discovery()["token_endpoint"], data=payload)
        except httpx.HTTPError as exc:
            raise ZitadelError("The identity provider could not be reached.") from exc
        if response.status_code >= 400:
            raise ZitadelError(f"token exchange failed ({response.status_code})")
        return response.json()

    def verify_id_token(self, id_token: str, *, nonce: str) -> dict:
        claims = self._decode(id_token, audience=self.client_id)
        if claims.get("nonce") != nonce:
            raise ZitadelError("nonce mismatch")
        return claims

    def end_session_url(self, *, post_logout_redirect_uri: str | None = None) -> str:
        endpoint = self.discovery()["end_session_endpoint"]
        params = {"client_id": self.client_id}
        if post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = post_logout_redirect_uri
        return f"{endpoint}?{urlencode(params)}"

    def _decode(
        self, token: str, *, audience: str | list[str] | None
    ) -> dict:
        """Verify a token issued by this Zitadel instance.

        ``audience=None`` skips audience checking on purpose: the delegated API
        accepts any app's user token, and the app is identified from the
        ``azp`` claim instead (see :meth:`client_ids_from_claims`).
        """
        key, algorithms = self._signing_key(token)
        try:
            if audience:
                return jwt.decode(
                    token,
                    key,
                    algorithms=algorithms,
                    audience=audience,
                    issuer=self.issuer.rstrip("/"),
                    options={"require": ["exp", "iat", "sub", "aud", "iss"]},
                    leeway=CLOCK_SKEW_SECONDS,
                )
            # PyJWT rejects a token that carries "aud" when no audience is
            # given, so the claim has to be switched off explicitly.
            return jwt.decode(
                token,
                key,
                algorithms=algorithms,
                issuer=self.issuer.rstrip("/"),
                options={"require": ["exp", "iat", "sub", "iss"], "verify_aud": False},
                leeway=CLOCK_SKEW_SECONDS,
            )
        except jwt.PyJWTError as exc:
            raise ZitadelError("token rejected") from exc

    def verify_access_token(self, token: str) -> dict[str, Any]:
        """Verify a signed access token from any app in the project."""
        return self._decode(token, audience=None)

    @staticmethod
    def client_ids_from_claims(claims: dict[str, Any]) -> list[str]:
        """Every client id a token could have been issued to.

        Zitadel is not consistent across token types: access tokens carry
        ``azp`` and often the client id inside ``aud``. Collect all of them and
        let the caller match against registered apps.
        """
        found: list[str] = []
        for key in ("azp", "client_id"):
            value = claims.get(key)
            if isinstance(value, str) and value:
                found.append(value)
        audience = claims.get("aud")
        if isinstance(audience, str):
            found.append(audience)
        elif isinstance(audience, list):
            found.extend(str(item) for item in audience if item)

        unique: list[str] = []
        for item in found:
            if item not in unique:
                unique.append(item)
        return unique

    def _signing_key(self, token: str) -> tuple[jwt.PyJWK, list[str]]:
        if self.jwks is not None:
            key_set = self.jwks
        else:
            try:
                key_set = _jwks_cached(self.issuer.rstrip("/"))
            except httpx.HTTPError as exc:
                raise ZitadelError("The identity provider keys could not be fetched.") from exc
        try:
            kid = jwt.get_unverified_header(token).get("kid")
        except jwt.PyJWTError as exc:
            raise ZitadelError("Malformed token.") from exc
        try:
            parsed = jwt.PyJWKSet.from_dict(key_set)
            key = parsed[kid] if kid else parsed.keys[0]
        except (jwt.PyJWTError, KeyError, IndexError) as exc:
            raise ZitadelError("Unknown signing key.") from exc

        algorithms = self.discovery().get("id_token_signing_alg_values_supported") or ["RS256"]
        usable = [alg for alg in algorithms if alg != "none"]
        if not usable:
            raise ZitadelError("The identity provider has no usable signing algorithm.")
        return key, usable

    @staticmethod
    def roles_from_claims(claims: dict[str, Any]) -> list[str]:
        raw = claims.get(ROLE_CLAIM)
        if isinstance(raw, dict):
            return sorted(str(key) for key in raw)
        if isinstance(raw, list):
            roles: set[str] = set()
            for item in raw:
                if isinstance(item, dict):
                    roles.update(str(key) for key in item)
            return sorted(roles)
        return []

    # ------------------------------------------------------------- bot calls

    def _bots_headers(self, *, connect: bool) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.bot_token}"}
        if connect:
            headers["Connect-Protocol-Version"] = "1"
        return headers

    def _bot_request(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        connect: bool = False,
    ) -> Any:
        try:
            response = self.http.request(
                method,
                f"{self.issuer.rstrip('/')}{path}",
                headers=self._bots_headers(connect=connect),
                json=json,
                params=params,
            )
        except httpx.HTTPError as exc:
            raise UpstreamError("Sistem log masuk tidak dapat dihubungi.") from exc

        if 200 <= response.status_code < 300:
            if response.status_code == 204 or not response.content:
                return {}
            try:
                return response.json()
            except ValueError:
                return {}

        if response.status_code == 404:
            raise NotFoundError("Rekod tidak dijumpai.")
        if response.status_code == 403:
            raise ForbiddenError("Akses pentadbir tidak mencukupi untuk tindakan ini.")
        if response.status_code == 409:
            raise ConflictError("Rekod itu sudah wujud.")
        if response.status_code in (400, 422):
            try:
                body = response.json()
                detail = str(body.get("message") or body.get("error") or "")
            except ValueError:
                detail = ""
            if detail:
                log.info("zitadel rejected request: %s", detail[:240])
            raise InvalidError("Permintaan tidak diterima. Sila semak maklumat.")
        raise UpstreamError("Ralat sistem. Cuba lagi.")

    # Users (v1 Management API: stable user-grant + human-user surface)

    def _map_user(self, user: dict[str, Any]) -> dict[str, Any]:
        human = user.get("human") or {}
        profile = human.get("profile") or {}
        email = (human.get("email") or {}).get("email") or ""
        first = profile.get("firstName") or ""
        last = profile.get("lastName") or ""
        display = (
            profile.get("displayName")
            or f"{first} {last}".strip()
            or user.get("userName")
            or email
            or "Pengguna"
        )
        details = user.get("details") or {}
        return {
            "id": str(user.get("id") or ""),
            "username": str(user.get("userName") or ""),
            "loginName": str(user.get("preferredLoginName") or user.get("userName") or ""),
            "displayName": str(display),
            "email": str(email),
            "state": str(user.get("state") or ""),
            "createdAt": ms_from_zitadel(details.get("creationDate")),
            "isMachine": "machine" in user,
        }

    def list_users(self, query: str, *, offset: int, limit: int) -> tuple[list[dict[str, Any]], int]:
        body: dict[str, Any] = {
            "offset": offset,
            "limit": limit,
            "queries": [{"typeQuery": {"type": "TYPE_HUMAN"}}],
        }
        clean = query.strip()
        if clean:
            if "@" in clean:
                body["queries"].append(
                    {"emailQuery": {"email": clean, "method": "TEXT_QUERY_METHOD_CONTAINS_IGNORE_CASE"}}
                )
            else:
                body["queries"].append(
                    {
                        "displayNameQuery": {
                            "displayName": clean,
                            "method": "TEXT_QUERY_METHOD_CONTAINS_IGNORE_CASE",
                        }
                    }
                )
        data = self._bot_request("POST", "/management/v1/users/_search", json=body)
        users = [self._map_user(item) for item in data.get("result", []) if "machine" not in item]
        total = int((data.get("details") or {}).get("totalResult") or 0)
        return users, total

    def get_user(self, user_id: str) -> dict[str, Any]:
        data = self._bot_request("GET", f"/management/v1/users/{user_id}")
        user = data.get("user") or data
        return self._map_user(user)

    def create_user(self, *, name: str, email: str) -> str:
        display = name.strip()
        first, _, last = display.partition(" ")
        first = first.strip() or display
        last = last.strip() or first
        body = {
            "userName": email.strip().lower(),
            "profile": {
                "firstName": first,
                "lastName": last,
                "displayName": display,
                "preferredLanguage": "en",
            },
            "email": {"email": email.strip().lower(), "isEmailVerified": True},
            # A random password suppresses Zitadel's initialization email. The
            # user can sign in with the org's IdP or use the password-reset flow.
            "password": secrets.token_urlsafe(32),
        }
        data = self._bot_request("POST", "/management/v1/users/human/_import", json=body)
        user_id = data.get("userId")
        if not user_id:
            raise UpstreamError("Pengguna tidak dapat dicipta. Cuba lagi.")
        return str(user_id)

    def send_password_reset(self, user_id: str) -> None:
        # v1 Management API: send the reset notification to the user's email.
        self._bot_request("POST", f"/management/v1/users/{user_id}/password/_reset", json={})

    def set_user_state(self, user_id: str, action: str) -> None:
        suffixes = {
            "deactivate": "_deactivate",
            "reactivate": "_reactivate",
            "lock": "_lock",
            "unlock": "_unlock",
        }
        suffix = suffixes.get(action)
        if suffix is None:
            raise InvalidError("Tindakan pengguna tidak sah.")
        self._bot_request("POST", f"/management/v1/users/{user_id}/{suffix}")

    def _authorizations_uncached(self) -> list[dict[str, Any]]:
        data = self._bot_request(
            "POST",
            "/zitadel.authorization.v2.AuthorizationService/ListAuthorizations",
            json={"pagination": {"offset": 0, "limit": 200}},
            connect=True,
        )
        result: list[dict[str, Any]] = []
        for item in data.get("authorizations") or []:
            project = item.get("project") or {}
            organization = item.get("organization") or {}
            user = item.get("user") or {}
            if str(project.get("id") or "") != self.project_id:
                continue
            if str(organization.get("id") or "") != self.org_id and str(
                user.get("organizationId") or ""
            ) != self.org_id:
                continue
            result.append(
                {
                    "id": str(item.get("id") or ""),
                    "userId": str(user.get("id") or ""),
                    "displayName": str(user.get("displayName") or ""),
                    "loginName": str(user.get("preferredLoginName") or ""),
                    "roles": [str(role.get("key") or "") for role in item.get("roles") or []],
                }
            )
        return result

    def list_authorizations(self, *, use_cache: bool = True) -> list[dict[str, Any]]:
        now = time.time()
        if use_cache and self._auth_cache is not None and self._auth_cache[0] > now:
            return list(self._auth_cache[1])
        items = self._authorizations_uncached()
        self._auth_cache = (now + AUTH_CACHE_SECONDS, items)
        return list(items)

    def _authorization_for(self, user_id: str, *, fresh: bool = False) -> dict[str, Any] | None:
        for item in self.list_authorizations(use_cache=not fresh):
            if item.get("userId") == user_id:
                return item
        return None

    def get_user_roles(self, user_id: str, *, fresh: bool = False) -> list[str]:
        now = time.time()
        if not fresh:
            cached = self._roles_cache.get(user_id)
            if cached is not None and cached[0] > now:
                return list(cached[1])
        auth = self._authorization_for(user_id, fresh=fresh)
        result = sorted(set(auth.get("roles") or [])) if auth else []
        self._roles_cache[user_id] = (now + ROLES_CACHE_SECONDS, result)
        return result

    def set_user_roles(self, user_id: str, role_keys: list[str]) -> None:
        clean = sorted({key.strip() for key in role_keys if key.strip()})
        granted = set(self.get_granted_role_keys())
        unknown = [key for key in clean if key not in granted]
        if unknown:
            raise InvalidError(
                "Jawatan belum tersedia: " + ", ".join(sorted(unknown))
            )

        auth = self._authorization_for(user_id, fresh=True)
        if not clean:
            if auth is not None:
                self._bot_request(
                    "POST",
                    "/zitadel.authorization.v2.AuthorizationService/DeleteAuthorization",
                    json={"id": auth["id"]},
                    connect=True,
                )
            self._roles_cache.pop(user_id, None)
            self._auth_cache = None
            return

        if auth is not None:
            self._bot_request(
                "POST",
                "/zitadel.authorization.v2.AuthorizationService/UpdateAuthorization",
                json={"id": auth["id"], "roleKeys": clean},
                connect=True,
            )
        else:
            self._bot_request(
                "POST",
                "/zitadel.authorization.v2.AuthorizationService/CreateAuthorization",
                json={
                    "userId": user_id,
                    "projectId": self.project_id,
                    "organizationId": self.org_id,
                    "roleKeys": clean,
                },
                connect=True,
            )
        self._roles_cache.pop(user_id, None)
        self._auth_cache = None

    # Project grant

    def get_project_grant(self) -> dict[str, Any]:
        data = self._bot_request(
            "POST",
            "/zitadel.project.v2.ProjectService/ListProjectGrants",
            json={"projectId": self.project_id, "pagination": {"offset": 0, "limit": 100}},
            connect=True,
        )
        grants = data.get("projectGrants") or []
        for grant in grants:
            if str(grant.get("grantedOrganizationId") or "") == self.org_id:
                return grant
        return {"grantedRoleKeys": [], "grantedOrganizationId": self.org_id}

    def get_granted_role_keys(self) -> list[str]:
        now = time.time()
        if self._grant_cache is not None and self._grant_cache[0] > now:
            return list(self._grant_cache[1])
        grant = self.get_project_grant()
        keys = sorted(str(key) for key in (grant.get("grantedRoleKeys") or []))
        self._grant_cache = (now + GRANT_CACHE_SECONDS, keys)
        return keys

    def update_project_grant(self, role_keys: list[str]) -> None:
        self._bot_request(
            "POST",
            "/zitadel.project.v2.ProjectService/UpdateProjectGrant",
            json={
                "projectId": self.project_id,
                "grantedOrganizationId": self.org_id,
                "roleKeys": sorted(set(role_keys)),
            },
            connect=True,
        )
        self._grant_cache = None

    def add_project_role(self, key: str, display_name: str, group: str) -> None:
        self._bot_request(
            "POST",
            "/zitadel.project.v2.ProjectService/AddProjectRole",
            json={
                "projectId": self.project_id,
                "roleKey": key,
                "displayName": display_name,
                "group": group,
            },
            connect=True,
        )

    def remove_project_role(self, key: str) -> None:
        self._bot_request(
            "POST",
            "/zitadel.project.v2.ProjectService/RemoveProjectRole",
            json={"projectId": self.project_id, "roleKey": key},
            connect=True,
        )

    # Applications

    def list_apps(self) -> list[dict[str, Any]]:
        data = self._bot_request(
            "POST",
            "/zitadel.application.v2.ApplicationService/ListApplications",
            json={"pagination": {"offset": 0, "limit": 100}},
            connect=True,
        )
        apps: list[dict[str, Any]] = []
        for item in data.get("applications") or []:
            if str(item.get("projectId") or "") != self.project_id:
                continue
            config = item.get("oidcConfiguration") or {}
            apps.append(
                {
                    "zitadelAppId": str(item.get("applicationId") or ""),
                    "clientId": str(config.get("clientId") or ""),
                    "name": str(item.get("name") or ""),
                    "redirectUris": list(config.get("redirectUris") or []),
                    "postLogoutRedirectUris": list(config.get("postLogoutRedirectUris") or []),
                    "status": "active" if "ACTIVE" in str(item.get("state") or "") else "inactive",
                    "authMethodType": str(config.get("authMethodType") or ""),
                    "accessTokenType": str(config.get("accessTokenType") or ""),
                }
            )
        return apps

    def create_app(
        self, *, name: str, redirect_uris: list[str], post_logout_uris: list[str]
    ) -> dict[str, Any]:
        body = {
            "name": name,
            "redirectUris": redirect_uris,
            "postLogoutRedirectUris": post_logout_uris,
            "responseTypes": ["OIDC_RESPONSE_TYPE_CODE"],
            "grantTypes": ["OIDC_GRANT_TYPE_AUTHORIZATION_CODE"],
            "appType": "OIDC_APP_TYPE_USER_AGENT",
            "authMethodType": "OIDC_AUTH_METHOD_TYPE_NONE",
            "devMode": self.dev_mode,
            "accessTokenType": "OIDC_TOKEN_TYPE_JWT",
            "idTokenRoleAssertion": True,
            "accessTokenRoleAssertion": True,
            "idTokenUserinfoAssertion": True,
        }
        data = self._bot_request(
            "POST",
            f"/management/v1/projects/{self.project_id}/apps/oidc",
            json=body,
        )
        return {
            "zitadelAppId": str(data.get("appId") or ""),
            "clientId": str(data.get("clientId") or ""),
            "clientSecret": data.get("clientSecret"),
        }


def build_zitadel(settings: Settings) -> ZitadelClient:
    return ZitadelClient(
        issuer=settings.zitadel_issuer.rstrip("/"),
        client_id=settings.zitadel_client_id,
        http=httpx.Client(timeout=15.0),
        bot_token=settings.zitadel_bot_token,
        org_id=settings.zitadel_org_id,
        project_id=settings.zitadel_project_id,
        owner_org_id=settings.zitadel_owner_org_id,
        ui_locale=settings.zitadel_ui_locale,
        dev_mode=not settings.is_production,
    )
