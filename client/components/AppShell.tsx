"use client";

import { useQueryClient } from "@tanstack/react-query";
import {
  AppWindow,
  LayoutDashboard,
  LogOut,
  Menu,
  ScrollText,
  Settings,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { LogoMark, SchoolCrest } from "@/components/Brand";
import { Avatar, Badge, Spinner } from "@/components/ui/bits";
import { apiPost, ApiError } from "@/lib/api-client";
import { titleCase } from "@/lib/format";
import { useMe } from "@/lib/queries";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard, superAdminOnly: false },
  { href: "/pengguna", label: "Pengguna", icon: Users, superAdminOnly: false },
  { href: "/aplikasi", label: "Aplikasi", icon: AppWindow, superAdminOnly: true },
  { href: "/jawatan", label: "Jawatan", icon: ShieldCheck, superAdminOnly: false },
  { href: "/aktiviti", label: "Aktiviti", icon: ScrollText, superAdminOnly: true },
  { href: "/tetapan", label: "Tetapan", icon: Settings, superAdminOnly: false },
];

const SUPER_ADMIN_ONLY = ["/aplikasi", "/aktiviti"];

const ROLE_LABELS: Record<string, string> = {
  super_admin: "Super Admin",
  admin_sekolah: "Admin Sekolah",
  guru_biasa: "Guru",
  guru_displin: "Guru Disiplin",
};

function sectionLabel(pathname: string): string {
  if (pathname === "/") return "Dashboard";
  const item = NAV.find(
    (entry) => entry.href !== "/" && pathname.startsWith(entry.href),
  );
  return item?.label ?? "Konsol IAM";
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const me = useMe();
  const [open, setOpen] = useState(false);

  async function signOut() {
    const data = await apiPost<{ logoutUrl: string | null }>("/api/auth/logout").catch(
      () => null,
    );
    queryClient.clear();
    window.location.href = data?.logoutUrl ?? "/login";
  }

  if (me.isLoading) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
        }}
      >
        <div className="iam-row">
          <LogoMark size={34} />
          <Spinner label="Memuatkan akaun" />
        </div>
      </div>
    );
  }

  if (me.isError || !me.data) {
    const status = me.error instanceof ApiError ? me.error.status : null;
    const denied = status === 403;
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "grid",
          placeItems: "center",
          padding: 24,
        }}
      >
        <div className="iam-login-card">
          <span className="iam-login-icon">
            <ShieldCheck size={22} />
          </span>
          <h1>{denied ? "Akses diperlukan" : "Sesi tidak tersedia"}</h1>
          <p>
            {denied
              ? "Akaun anda tiada akses ke MITS IAM. Hubungi pentadbir."
              : "Kami tidak dapat mengesahkan akaun anda. Log masuk semula."}
          </p>
          <div className="iam-login-form">
            <button type="button" className="iam-btn iam-btn--primary" onClick={() => void signOut()}>
              <LogOut size={15} />
              Log keluar
            </button>
            {!denied ? (
              <button
                type="button"
                className="iam-btn iam-btn--ghost"
                onClick={() => void me.refetch()}
              >
                Cuba lagi
              </button>
            ) : null}
          </div>
        </div>
      </div>
    );
  }

  const user = me.data;
  const canSeeEverything = Boolean(user.isSuperAdmin);
  const nav = canSeeEverything
    ? NAV
    : NAV.filter((item) => !item.superAdminOnly);
  const restricted =
    !canSeeEverything &&
    SUPER_ADMIN_ONLY.some(
      (path) => pathname === path || pathname.startsWith(`${path}/`),
    );
  const primaryRole =
    user.roles.find((role) => role === "super_admin") ??
    user.roles.find((role) => role === "admin_sekolah") ??
    user.roles[0];
  const roleLabel = primaryRole
    ? (ROLE_LABELS[primaryRole] ?? titleCase(primaryRole))
    : "Tiada jawatan";
  const currentSection = sectionLabel(pathname);

  return (
    <div className="iam-app">
      {open ? (
        <button
          type="button"
          className="iam-rail-scrim"
          aria-label="Tutup navigasi"
          onClick={() => setOpen(false)}
        />
      ) : null}

      <aside className={cn("iam-rail", open && "is-open")} aria-label="Navigasi utama">
        <div>
          <Link href="/" className="iam-rail-brand">
            <LogoMark />
            <span className="iam-brand-text">
              <strong>MITS IAM</strong>
              <span>Konsol Identiti</span>
            </span>
          </Link>

          <p className="iam-rail-section">Konsol</p>
          <nav className="iam-rail-nav">
            {nav.map((item) => {
              const active =
                item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn("iam-rail-link", active && "is-active")}
                  onClick={() => setOpen(false)}
                >
                  <item.icon size={17} />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="iam-rail-school">
            <SchoolCrest height={30} />
            <span className="iam-rail-school-text">
              <strong>Sekolah MITS</strong>
              <span>Profesionalis Quranik</span>
            </span>
          </div>
        </div>

        <div className="iam-rail-bottom">
          <div className="iam-rail-user">
            <Avatar name={user.name} size={34} />
            <span className="iam-rail-user-text">
              <strong>{user.name}</strong>
              <span>{user.email}</span>
            </span>
            <button
              type="button"
              className="iam-rail-logout"
              onClick={() => void signOut()}
              aria-label="Log keluar"
              title="Log keluar"
            >
              <LogOut size={15} />
            </button>
          </div>
          <div style={{ padding: "2px 6px" }}>
            <Badge tone={primaryRole === "super_admin" ? "gold" : "green"}>
              {roleLabel}
            </Badge>
          </div>
        </div>
      </aside>

      <div className="iam-main">
        <header className="iam-topbar">
          <div className="iam-topbar-left">
            <button
              type="button"
              className="iam-mobile-toggle"
              aria-label={open ? "Tutup navigasi" : "Buka navigasi"}
              aria-expanded={open}
              onClick={() => setOpen((value) => !value)}
            >
              {open ? <X size={17} /> : <Menu size={17} />}
            </button>
            <Link href="/" className="iam-mobile-brand" onClick={() => setOpen(false)}>
              <LogoMark size={30} />
              MITS IAM
            </Link>
            <span className="iam-topbar-context">
              MITS IAM <span aria-hidden="true">/</span> <strong>{currentSection}</strong>
            </span>
          </div>
          <div className="iam-topbar-right">
            <Badge tone="green">
              <span className="iam-topbar-dot" aria-hidden="true" />
              MITS Account
            </Badge>
            <Link href="/tetapan" aria-label="Tetapan akaun" title="Tetapan akaun">
              <Avatar name={user.name} size={30} />
            </Link>
          </div>
        </header>

        <main className="iam-view">
          {restricted ? (
            <div style={{ minHeight: "50vh", display: "grid", placeItems: "center" }}>
              <div className="iam-login-card">
                <span className="iam-login-icon">
                  <ShieldCheck size={22} />
                </span>
                <h1>Akses terhad</h1>
                <p>Halaman ini hanya untuk Super Admin.</p>
                <div className="iam-login-form">
                  <Link href="/" className="iam-btn iam-btn--primary">
                    Kembali ke Dashboard
                  </Link>
                </div>
              </div>
            </div>
          ) : (
            children
          )}
        </main>
      </div>
    </div>
  );
}
