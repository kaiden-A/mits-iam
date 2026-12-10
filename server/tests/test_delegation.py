import httpx
import pytest

from app.config import Settings
from app.models import RegisteredApp
from app.services.app_services import validate_delegation
from app.services.delegation_services import (
    _assert_role_allowed,
    _manageable_roles,
    apply_role,
    resolve_app,
)
from app.services.errors import ForbiddenError, InvalidError
from app.services.zitadel import ZitadelClient


class StubZitadel(ZitadelClient):
    """Zitadel stand-in with a fixed grant. No network calls."""

    def __init__(self, granted: list[str]) -> None:
        super().__init__(
            issuer="https://example.zitadel.cloud",
            client_id="console-client",
            http=httpx.Client(),
            bot_token="",
            org_id="org",
            project_id="project",
            owner_org_id="owner",
        )
        self._granted = granted

    def get_granted_role_keys(self) -> list[str]:
        return list(self._granted)


def _settings() -> Settings:
    return Settings(
        database_url="postgresql://user:pass@localhost/db",
        zitadel_admin_roles="super_admin,admin_sekolah",
        zitadel_super_admin_role="super_admin",
        teacher_roles="guru_biasa,guru_displin",
    )


def _app(
    assignable: list[str] | None = None, delegator: list[str] | None = None
) -> RegisteredApp:
    return RegisteredApp(
        zitadel_app_id="zitadel-app",
        client_id="warden-client",
        name="Sistem Laporan Warden",
        slug="sistem-laporan-warden",
        allowed_role_keys=["warden", "ketua_warden"],
        assignable_role_keys=assignable if assignable is not None else ["warden"],
        delegator_role_keys=delegator if delegator is not None else ["ketua_warden"],
        redirect_uris=["https://warden.example/callback"],
    )


def _zitadel() -> StubZitadel:
    return StubZitadel(["guru_biasa", "guru_displin", "warden", "ketua_warden"])


def test_client_ids_from_claims_covers_azp_and_audience() -> None:
    claims = {"azp": "warden-client", "aud": ["project-id", "warden-client"]}
    assert ZitadelClient.client_ids_from_claims(claims) == ["warden-client", "project-id"]
    assert ZitadelClient.client_ids_from_claims({"aud": "solo"}) == ["solo"]
    assert ZitadelClient.client_ids_from_claims({}) == []


class _FakeDb:
    """Returns the app whose client_id the statement asks for."""

    def __init__(self, apps: list[RegisteredApp]) -> None:
        self.apps = apps

    def scalar(self, statement):
        params = statement.compile().params
        wanted = next(iter(params.values()), None)
        for app in self.apps:
            if app.client_id == wanted:
                return app
        return None


def test_resolve_app_prefers_client_id_over_the_project_audience() -> None:
    warden = _app()
    other = RegisteredApp(
        zitadel_app_id="other-app",
        client_id="test-client",
        name="test",
        slug="test",
        allowed_role_keys=[],
        assignable_role_keys=[],
        delegator_role_keys=[],
        redirect_uris=[],
    )
    # The old unordered IN query could pick `other` first and hand the caller
    # the wrong app's empty delegation config.
    db = _FakeDb([other, warden])
    claims = {
        "client_id": "warden-client",
        "aud": ["test-client", "warden-client", "project-id"],
    }
    resolved = resolve_app(db, claims)  # type: ignore[arg-type]
    assert resolved.client_id == "warden-client"


def test_apply_role_is_additive_and_idempotent() -> None:
    assert apply_role(["guru_biasa"], "warden", assign=True) == ["guru_biasa", "warden"]
    assert apply_role(["guru_biasa", "warden"], "warden", assign=True) == [
        "guru_biasa",
        "warden",
    ]
    assert apply_role(["guru_biasa", "warden"], "warden", assign=False) == ["guru_biasa"]
    assert apply_role(["guru_biasa"], "warden", assign=False) == ["guru_biasa"]
    # A role nobody granted is never invented.
    assert apply_role(["guru_biasa"], "admin_sekolah", assign=False) == ["guru_biasa"]


def test_validate_delegation_accepts_a_warden_setup() -> None:
    assignable, delegator = validate_delegation(
        _zitadel(), _settings(), ["warden"], ["ketua_warden"]
    )
    assert assignable == ["warden"]
    assert delegator == ["ketua_warden"]


def test_validate_delegation_rejects_admin_roles() -> None:
    with pytest.raises(InvalidError):
        validate_delegation(_zitadel(), _settings(), ["admin_sekolah"], ["ketua_warden"])


def test_validate_delegation_rejects_self_delegation() -> None:
    with pytest.raises(InvalidError):
        validate_delegation(_zitadel(), _settings(), ["ketua_warden"], ["ketua_warden"])


def test_validate_delegation_requires_a_manager() -> None:
    with pytest.raises(InvalidError):
        validate_delegation(_zitadel(), _settings(), ["warden"], [])


def test_validate_delegation_rejects_ungranted_roles() -> None:
    with pytest.raises(InvalidError):
        validate_delegation(_zitadel(), _settings(), ["warden_baharu"], ["ketua_warden"])


def test_app_may_only_touch_its_own_assignable_roles() -> None:
    settings = _settings()
    app = _app()
    _assert_role_allowed(app, "warden", settings)
    with pytest.raises(ForbiddenError):
        _assert_role_allowed(app, "guru_biasa", settings)
    with pytest.raises(ForbiddenError):
        _assert_role_allowed(app, "super_admin", settings)
    with pytest.raises(ForbiddenError):
        _assert_role_allowed(app, "ketua_warden", settings)


def test_manageable_roles_requires_the_delegator_role() -> None:
    settings = _settings()
    app = _app()
    assert _manageable_roles(app, ["ketua_warden"], settings) == ["warden"]
    assert _manageable_roles(app, ["warden"], settings) == []
    assert _manageable_roles(app, ["guru_biasa"], settings) == []


def test_manageable_roles_hides_blocked_roles() -> None:
    settings = _settings()
    app = _app(assignable=["warden", "admin_sekolah"], delegator=["ketua_warden"])
    assert _manageable_roles(app, ["ketua_warden"], settings) == ["warden"]
