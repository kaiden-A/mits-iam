"use client";

import { useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AppWindow,
  ArrowRight,
  Plus,
  RefreshCw,
  ShieldCheck,
  UserCheck,
  Users,
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

import { Badge, EmptyState, RoleChip, Skeleton } from "@/components/ui/bits";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiPost } from "@/lib/api-client";
import { actionLabel, formatDateTime, roleName } from "@/lib/format";
import { useApps, useAudit, useMe, useRoles, useUsers } from "@/lib/queries";

export default function DashboardPage() {
  const me = useMe();
  const canSeeApps = Boolean(me.data?.isSuperAdmin);
  const users = useUsers("", 0, 5);
  const apps = useApps(canSeeApps);
  const roles = useRoles();
  const audit = useAudit(0, 6, canSeeApps);
  const queryClient = useQueryClient();

  const roleList = roles.data?.roles ?? [];
  const appList = apps.data?.apps ?? [];
  const totalAssignments =
    roleList.reduce((sum, role) => sum + role.assignedUsers, 0) ?? 0;
  const warning =
    (canSeeApps ? apps.data?.warning : null) ?? roles.data?.grantWarning;

  async function syncApps() {
    try {
      await apiPost("/api/apps/sync");
      await queryClient.invalidateQueries({ queryKey: ["apps"] });
      toast.success("Aplikasi disegerakkan.");
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Gagal menyegerakkan aplikasi.");
    }
  }

  return (
    <Page>
      <PageHeader
        eyebrow="Ringkasan"
        title="Selamat kembali."
        description={
          canSeeApps
            ? "Pantau pengguna, jawatan dan akses aplikasi MITS."
            : "Pantau pengguna dan jawatan MITS."
        }
        actions={
          <>
            <Link className="iam-btn iam-btn--ghost" href="/pengguna/baru">
              <Plus size={15} /> Tambah Pengguna
            </Link>
            {canSeeApps ? (
              <Link className="iam-btn iam-btn--primary" href="/aplikasi/baru">
                <Plus size={15} /> Daftar Aplikasi
              </Link>
            ) : null}
          </>
        }
      />

      {warning ? (
        <div className="iam-alert iam-alert--warning">
          <ShieldCheck size={16} />
          <div className="iam-alert-body">
            <strong>Perlu semakan</strong>
            <span>{warning}</span>
            <div className="iam-alert-actions">
              <Link href="/jawatan" className="iam-link iam-small">
                Lihat jawatan <ArrowRight size={12} style={{ display: "inline" }} />
              </Link>
            </div>
          </div>
        </div>
      ) : null}

      <div className={canSeeApps ? "iam-stat-grid" : "iam-stat-grid iam-stat-grid--three"}>
        <article className="iam-stat">
          <div className="iam-stat-top">
            <p className="iam-stat-label">Pengguna</p>
            <span className="iam-stat-icon">
              <Users size={16} />
            </span>
          </div>
          <div className="iam-stat-value">
            {users.data ? users.data.total : <Skeleton style={{ width: 52, height: 30 }} />}
          </div>
          <p className="iam-stat-hint">Guru dan pentadbir MITS.</p>
        </article>

        {canSeeApps ? (
          <article className="iam-stat">
            <div className="iam-stat-top">
              <p className="iam-stat-label">Aplikasi</p>
              <span className="iam-stat-icon iam-stat-icon--blue">
                <AppWindow size={16} />
              </span>
            </div>
            <div className="iam-stat-value">
              {apps.data ? appList.length : <Skeleton style={{ width: 40, height: 30 }} />}
            </div>
            <p className="iam-stat-hint">Aplikasi yang didaftarkan.</p>
          </article>
        ) : null}

        <article className="iam-stat">
          <div className="iam-stat-top">
            <p className="iam-stat-label">Jawatan</p>
            <span className="iam-stat-icon iam-stat-icon--gold">
              <ShieldCheck size={16} />
            </span>
          </div>
          <div className="iam-stat-value">
            {roles.data ? roleList.length : <Skeleton style={{ width: 34, height: 30 }} />}
          </div>
          <p className="iam-stat-hint">Jawatan untuk semua aplikasi.</p>
        </article>

        <article className="iam-stat">
          <div className="iam-stat-top">
            <p className="iam-stat-label">Penetapan</p>
            <span className="iam-stat-icon iam-stat-icon--muted">
              <UserCheck size={16} />
            </span>
          </div>
          <div className="iam-stat-value">
            {roles.data ? totalAssignments : <Skeleton style={{ width: 44, height: 30 }} />}
          </div>
          <p className="iam-stat-hint">Jawatan yang diberi kepada pengguna.</p>
        </article>
      </div>

      {canSeeApps ? (
        <div className="iam-grid-2">
          <SectionCard
            title="Aplikasi & akses"
            description="Jawatan yang dibenarkan untuk setiap aplikasi."
            actions={
              <button
                type="button"
                className="iam-btn iam-btn--subtle iam-btn--sm"
                onClick={() => void syncApps()}
              >
                <RefreshCw size={13} /> Segerakkan
              </button>
            }
          >
            {apps.isLoading ? (
              <div className="iam-stack">
                <Skeleton style={{ height: 42 }} />
                <Skeleton style={{ height: 42 }} />
                <Skeleton style={{ height: 42 }} />
              </div>
            ) : appList.length === 0 ? (
              <EmptyState
                icon={<AppWindow size={18} />}
                title="Belum ada aplikasi"
                body="Aplikasi yang didaftarkan akan muncul di sini."
                action={
                  <Link href="/aplikasi/baru" className="iam-btn iam-btn--primary iam-btn--sm">
                    Daftar Aplikasi
                  </Link>
                }
              />
            ) : (
              <div className="iam-stack">
                {appList.map((app) => (
                  <Link
                    key={app.id}
                    href={`/aplikasi/${app.id}`}
                    className="iam-access-row"
                    style={{ textDecoration: "none" }}
                  >
                    <div className="iam-access-main">
                      <div className="iam-row">
                        <span
                          className={`iam-app-icon${app.isConsole ? " iam-app-icon--console" : ""}`}
                          style={{ width: 30, height: 30, borderRadius: 8 }}
                        >
                          {app.isConsole ? <ShieldCheck size={14} /> : <AppWindow size={14} />}
                        </span>
                        <strong>{app.name}</strong>
                        {app.isConsole ? <Badge tone="gold">Konsol</Badge> : null}
                      </div>
                      <span className="iam-small iam-muted">
                        {app.description || `${app.allowedRoleKeys.length} jawatan`}
                      </span>
                      <div className="iam-access-roles">
                        {app.allowedRoleKeys.length === 0 ? (
                          <Badge tone="gold">Belum disediakan</Badge>
                        ) : (
                          app.allowedRoleKeys.map((key) => (
                            <RoleChip key={key} role={key} label={roleName(key, roleList)} />
                          ))
                        )}
                      </div>
                    </div>
                    <ArrowRight size={15} className="iam-muted" />
                  </Link>
                ))}
              </div>
            )}
          </SectionCard>
  
          <SectionCard
            title="Aktiviti terkini"
            description="Perubahan terkini dalam MITS IAM."
            actions={
              <Link href="/aktiviti" className="iam-btn iam-btn--subtle iam-btn--sm">
                Semua <ArrowRight size={13} />
              </Link>
            }
          >
            {audit.isLoading ? (
              <div className="iam-stack">
                <Skeleton style={{ height: 28 }} />
                <Skeleton style={{ height: 28 }} />
                <Skeleton style={{ height: 28 }} />
              </div>
            ) : (audit.data?.events.length ?? 0) === 0 ? (
              <EmptyState
                icon={<Activity size={18} />}
                title="Belum ada aktiviti"
                body="Perubahan pengguna, jawatan dan aplikasi akan muncul di sini."
              />
            ) : (
              <div className="iam-activity">
                {audit.data?.events.map((event) => (
                  <div className="iam-activity-row" key={event.id}>
                    <span className="iam-activity-dot" />
                    <div className="iam-activity-main">
                      <strong>{actionLabel(event.action)}</strong>
                      <span>
                        {event.actorName || "Sistem"}
                        {event.targetName ? ` · ${event.targetName}` : ""}
                      </span>
                    </div>
                    <span className="iam-activity-time">{formatDateTime(event.createdAt)}</span>
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        </div>
      ) : null}

      <SectionCard
        title="Jawatan sepintas lalu"
        description={
          canSeeApps
            ? "Jawatan yang digunakan oleh aplikasi MITS."
            : "Jawatan yang tersedia untuk pengguna MITS."
        }
        actions={
          <Link href="/jawatan" className="iam-btn iam-btn--ghost iam-btn--sm">
            {canSeeApps ? "Urus jawatan" : "Lihat jawatan"} <ArrowRight size={13} />
          </Link>
        }
      >
        {roles.isLoading ? (
          <div className="iam-grid-3">
            <Skeleton style={{ height: 90 }} />
            <Skeleton style={{ height: 90 }} />
            <Skeleton style={{ height: 90 }} />
          </div>
        ) : roleList.length === 0 ? (
          <EmptyState
            icon={<ShieldCheck size={18} />}
            title="Katalog jawatan kosong"
            body={
              canSeeApps
                ? "Tambah jawatan untuk digunakan oleh pengguna dan aplikasi."
                : "Jawatan akan muncul di sini selepas ditambah oleh Super Admin."
            }
            action={
              <Link href="/jawatan" className="iam-btn iam-btn--primary iam-btn--sm">
                Urus jawatan
              </Link>
            }
          />
        ) : (
          <div className="iam-grid-3">
            {roleList.map((role) => (
              <div className="iam-role-card" key={role.key}>
                <div className="iam-role-card-head">
                  <div>
                    <h3>{role.displayName}</h3>
                  </div>
                  <Badge tone={role.isGranted ? "green" : "gold"}>
                    {role.isGranted ? "Tersedia" : "Belum tersedia"}
                  </Badge>
                </div>
                <div className="iam-role-card-meta">
                  <span>
                    <strong>{role.assignedUsers}</strong> pengguna
                  </span>
                  {canSeeApps ? (
                    <span>
                      <strong>{role.apps.length}</strong> aplikasi
                    </span>
                  ) : null}
                </div>
                <div className="iam-chip-row">
                  {role.group ? <span className="iam-chip">{role.group}</span> : null}
                </div>
              </div>
            ))}
          </div>
        )}
      </SectionCard>
    </Page>
  );
}
