from fastapi.testclient import TestClient

from app.main import app
from app.utils import local_path, role_key, slugify

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_local_path_rejects_open_redirects() -> None:
    assert local_path("/pengguna") == "/pengguna"
    assert local_path("//evil.example") == "/"
    assert local_path("https://evil.example") == "/"


def test_role_key_normalization() -> None:
    assert role_key("Guru Disiplin") == "guru_disiplin"
    assert role_key("guru_displin") == "guru_displin"
    assert role_key("  Super Admin  ") == "super_admin"


def test_slugify() -> None:
    assert slugify("Booking System") == "booking-system"
