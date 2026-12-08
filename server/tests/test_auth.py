import pytest
from httpx import Client as HttpClient

from app.config import Settings
from app.services.app_services import validate_redirect_uris
from app.services.auth_services import has_admin_role, has_super_admin
from app.services.errors import ForbiddenError, InvalidError
from app.services.user_services import _guard_super_admin_role
from app.services.zitadel import ROLE_CLAIM, ZitadelClient


def test_roles_from_claims() -> None:
    claims = {ROLE_CLAIM: {"guru_biasa": {"org": "mitsai"}, "admin_sekolah": {"org": "mitsai"}}}
    assert ZitadelClient.roles_from_claims(claims) == ["admin_sekolah", "guru_biasa"]
    assert ZitadelClient.roles_from_claims({}) == []


def test_admin_role_matching() -> None:
    settings = Settings(
        database_url="postgresql://user:pass@localhost/db",
        zitadel_admin_roles="super_admin,admin_sekolah",
        zitadel_super_admin_role="super_admin",
    )
    assert has_admin_role(["guru_biasa"], settings) is False
    assert has_admin_role(["admin_sekolah"], settings) is True
    assert has_super_admin(["admin_sekolah"], settings) is False
    assert has_super_admin(["super_admin"], settings) is True


def test_authorize_scope_contains_allowed_org() -> None:
    with HttpClient() as http:
        client = ZitadelClient(
            issuer="https://example.zitadel.cloud",
            client_id="client",
            http=http,
            bot_token="",
            org_id="390878491026937353",
            project_id="project",
            owner_org_id="owner",
        )
        scope = client.authorize_scope
        assert scope.startswith("openid profile email")
        assert "urn:zitadel:iam:org:id:390878491026937353" in scope
        assert "urn:zitadel:iam:user:resourceowner" in scope


def test_super_admin_role_assignment_guard() -> None:
    settings = Settings(
        database_url="postgresql://user:pass@localhost/db",
        zitadel_super_admin_role="super_admin",
    )
    _guard_super_admin_role(
        ["guru_biasa"], actor_is_super_admin=False, settings=settings
    )
    with pytest.raises(ForbiddenError):
        _guard_super_admin_role(
            ["super_admin"], actor_is_super_admin=False, settings=settings
        )
    _guard_super_admin_role(
        ["super_admin"], actor_is_super_admin=True, settings=settings
    )


def test_redirect_uri_validation() -> None:
    assert validate_redirect_uris(["http://localhost:3000/api/auth/callback"]) == [
        "http://localhost:3000/api/auth/callback"
    ]
    with pytest.raises(InvalidError):
        validate_redirect_uris(["http://evil.example/callback"])
    with pytest.raises(InvalidError):
        validate_redirect_uris(["https://app.example/callback#fragment"])
