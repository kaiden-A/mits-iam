import type { Role } from "@/lib/types";

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function formatDate(value: number | null | undefined): string {
  if (!value) return "—";
  return new Intl.DateTimeFormat("ms-MY", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function formatDateTime(value: number | null | undefined): string {
  if (!value) return "—";
  return new Intl.DateTimeFormat("ms-MY", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

export function titleCase(value: string): string {
  return value
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase())
    .trim();
}

export function roleName(key: string, roles?: Pick<Role, "key" | "displayName">[]): string {
  return roles?.find((role) => role.key === key)?.displayName ?? titleCase(key);
}

export function roleTone(key: string): "green" | "gold" | "blue" | "muted" | "danger" {
  if (key === "super_admin") return "gold";
  if (key === "admin_sekolah") return "blue";
  if (key === "guru_displin") return "green";
  if (key === "guru_biasa") return "muted";
  return "green";
}

export function stateLabel(state: string): string {
  switch (state) {
    case "USER_STATE_ACTIVE":
      return "Aktif";
    case "USER_STATE_INACTIVE":
      return "Tidak aktif";
    case "USER_STATE_LOCKED":
      return "Dikunci";
    case "USER_STATE_SUSPENDED":
      return "Digantung";
    case "USER_STATE_INITIAL":
      return "Belum aktif";
    default:
      return "Tidak diketahui";
  }
}

export function stateTone(state: string): "green" | "gold" | "danger" | "muted" {
  if (state === "USER_STATE_ACTIVE") return "green";
  if (state === "USER_STATE_INITIAL") return "gold";
  if (state === "USER_STATE_LOCKED" || state === "USER_STATE_SUSPENDED") return "danger";
  return "muted";
}

export function actionLabel(action: string): string {
  const labels: Record<string, string> = {
    "user.create": "Tambah pengguna",
    "user.roles.update": "Kemas kini jawatan",
    "user.reset_password": "Tetapan semula kata laluan",
    "user.deactivate": "Nyahaktif pengguna",
    "user.reactivate": "Aktifkan pengguna",
    "user.lock": "Kunci pengguna",
    "user.unlock": "Buka kunci pengguna",
    "role.create": "Tambah jawatan",
    "role.delete": "Padam jawatan",
    "role.grant_sync": "Segerakkan jawatan",
    "app.create": "Daftar aplikasi",
    "app.update": "Kemas kini aplikasi",
  };
  return labels[action] ?? titleCase(action.replace(/\./g, " "));
}

export function appStatusLabel(status: string): string {
  switch (status) {
    case "active":
      return "Aktif";
    case "inactive":
      return "Tidak aktif";
    case "missing":
      return "Tidak dijumpai";
    default:
      return titleCase(status);
  }
}

export function pluralize(count: number, singular: string, plural: string): string {
  return count === 1 ? singular : plural;
}

export function slugifyKey(value: string): string {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 64);
}
