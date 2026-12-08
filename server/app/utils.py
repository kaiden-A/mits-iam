import re
from datetime import UTC, datetime

ROLE_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")


def local_path(value: str | None, *, default: str = "/") -> str:
    """Same-site redirect targets only: "/..." but never "//host"."""
    if not value or not value.startswith("/") or value.startswith("//"):
        return default
    return value


def to_ms(value: datetime | None) -> int | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return int(value.timestamp() * 1000)


def from_ms(value: int | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value / 1000, tz=UTC)


def parse_zitadel_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def ms_from_zitadel(value: str | None) -> int | None:
    return to_ms(parse_zitadel_date(value))


def slugify(value: str, *, fallback: str = "app") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return (slug or fallback)[:80]


def role_key(value: str) -> str:
    key = re.sub(r"[^a-z0-9_]+", "_", value.strip().lower()).strip("_")
    if not key or not key[0].isalpha():
        key = f"role_{key}" if key else "role"
    return key[:64]
