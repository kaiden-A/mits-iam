"use client";

import { useQueryClient } from "@tanstack/react-query";
import {
  AppWindow,
  ArrowRight,
  Plus,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

import { Badge, EmptyState, RoleChip, Skeleton } from "@/components/ui/bits";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiPost } from "@/lib/api-client";
import { appStatusLabel, roleName } from "@/lib/format";
import { useApps, useMe, useRoles } from "@/lib/queries";

export default function AppsPage() {
  const apps = useApps();
  const roles = useRoles();
  const me = useMe();
  const canManage = Boolean(me.data?.isSuperAdmin);
  const queryClient = useQueryClient();
  const roleList = roles.data?.roles ?? [];
  const appList = apps.data?.apps ?? [];

  async function sync() {
    try {
      await apiPost("/api/apps/sync");
      await queryClient.invalidateQueries({ queryKey: ["apps"] });
      await queryClient.invalidateQueries({ queryKey: ["roles"] });
      toast.success("Aplikasi disegerakkan.");
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Gagal menyegerakkan aplikasi.");
    }
  }

  return (
    <Page>
      <PageHeader
        eyebrow="Integrasi"
        title="Aplikasi"
        description="Aplikasi MITS dan jawatan yang dibenarkan."
        actions={
          <>
            <button type="button" className="iam-btn iam-btn--ghost" onClick={() => void sync()}>
              <RefreshCw size={15} /> Segerakkan
            </button>
            {canManage ? (
              <Link className="iam-btn iam-btn--primary" href="/aplikasi/baru">
                <Plus size={15} /> Daftar Aplikasi
              </Link>
            ) : null}
          </>
        }
      />

      {apps.data?.warning ? (
        <div className="iam-alert iam-alert--warning">
          <ShieldCheck size={16} />
          <div className="iam-alert-body">
            <strong>Data aplikasi tidak lengkap</strong>
            <span>{apps.data.warning}</span>
          </div>
        </div>
      ) : null}

      {apps.isLoading ? (
        <div className="iam-app-grid">
          <Skeleton style={{ height: 180 }} />
          <Skeleton style={{ height: 180 }} />
          <Skeleton style={{ height: 180 }} />
          <Skeleton style={{ height: 180 }} />
        </div>
      ) : apps.isError ? (
        <div className="iam-alert iam-alert--danger">
          {apps.error instanceof Error ? apps.error.message : "Gagal memuatkan aplikasi."}
        </div>
      ) : appList.length === 0 ? (
        <SectionCard>
          <EmptyState
            icon={<AppWindow size={18} />}
            title="Belum ada aplikasi"
            body="Aplikasi yang didaftarkan akan muncul di sini."
            action={
              canManage ? (
                <Link href="/aplikasi/baru" className="iam-btn iam-btn--primary iam-btn--sm">
                  <Plus size={14} /> Daftar Aplikasi
                </Link>
              ) : undefined
            }
          />
        </SectionCard>
      ) : (
        <div className="iam-app-grid">
          {appList.map((app) => (
            <Link key={app.id} href={`/aplikasi/${app.id}`} className="iam-app-card">
              <div className="iam-app-card-head">
                <div className="iam-row">
                  <span className={`iam-app-icon${app.isConsole ? " iam-app-icon--console" : ""}`}>
                    {app.isConsole ? <ShieldCheck size={17} /> : <AppWindow size={17} />}
                  </span>
                  <div style={{ minWidth: 0 }}>
                    <h3 className="iam-app-title">{app.name}</h3>
                  </div>
                </div>
                <Badge tone={app.status === "active" ? "green" : "muted"}>
                  {appStatusLabel(app.status)}
                </Badge>
              </div>

              <p className="iam-small iam-muted" style={{ margin: 0, minHeight: 34 }}>
                {app.description || "Tiada deskripsi."}
              </p>

              <div className="iam-chip-row">
                {app.isConsole ? <Badge tone="gold">Aplikasi konsol</Badge> : null}
                {app.allowedRoleKeys.length === 0 ? (
                  <Badge tone="gold">Belum disediakan</Badge>
                ) : (
                  app.allowedRoleKeys.map((key) => (
                    <RoleChip key={key} role={key} label={roleName(key, roleList)} />
                  ))
                )}
              </div>

              <div className="iam-row iam-row--between" style={{ marginTop: "auto" }}>
                <span className="iam-small iam-muted">
                  {app.allowedRoleKeys.length} jawatan
                </span>
                <span className="iam-link iam-small">
                  Urus <ArrowRight size={12} style={{ display: "inline" }} />
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}

    </Page>
  );
}
