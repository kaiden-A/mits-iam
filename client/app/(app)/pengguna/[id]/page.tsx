"use client";

import { useQueryClient } from "@tanstack/react-query";
import {
  AppWindow,
  KeyRound,
  Lock,
  Save,
  ShieldCheck,
  Unlock,
  UserX,
  RotateCcw,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import { RolePicker } from "@/components/RolePicker";
import {
  Avatar,
  Badge,
  EmptyState,
  RoleChip,
  Skeleton,
  StateBadge,
} from "@/components/ui/bits";
import { ConfirmDialog } from "@/components/ui/confirm";
import { BackLink, Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiPost, apiPut } from "@/lib/api-client";
import { formatDate, roleName } from "@/lib/format";
import { useMe, useRoles, useUser } from "@/lib/queries";
import type { ActionOut, UserRolesOut } from "@/lib/types";

type UserAction =
  | "reset_password"
  | "deactivate"
  | "reactivate"
  | "lock"
  | "unlock";

function actionCopy(action: UserAction) {
  switch (action) {
    case "deactivate":
      return {
        title: "Nyahaktifkan pengguna?",
        description:
          "Pengguna tidak akan dapat log masuk ke aplikasi MITS. Data dan jawatan mereka kekal.",
        confirmLabel: "Nyahaktifkan",
        destructive: true,
      };
    case "reactivate":
      return {
        title: "Aktifkan semula pengguna?",
        description: "Pengguna akan boleh log masuk semula ke aplikasi yang dibenarkan.",
        confirmLabel: "Aktifkan",
        destructive: false,
      };
    case "lock":
      return {
        title: "Kunci pengguna?",
        description:
          "Akaun dikunci serta-merta. Pentadbir boleh membuka kunci kemudian.",
        confirmLabel: "Kunci",
        destructive: true,
      };
    case "unlock":
      return {
        title: "Buka kunci pengguna?",
        description: "Akaun akan kembali aktif untuk log masuk.",
        confirmLabel: "Buka kunci",
        destructive: false,
      };
    default:
      return {
        title: "Teruskan?",
        description: "",
        confirmLabel: "Sahkan",
        destructive: false,
      };
  }
}

export default function UserDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const user = useUser(id);
  const roles = useRoles();
  const me = useMe();
  const canAssignSuperAdmin = Boolean(me.data?.isSuperAdmin);
  const queryClient = useQueryClient();

  const [selectedOverride, setSelectedOverride] = useState<string[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirmAction, setConfirmAction] = useState<UserAction | null>(null);

  const roleList = roles.data?.roles ?? [];
  const selected = selectedOverride ?? user.data?.roles ?? [];
  const dirty =
    user.data !== undefined &&
    selectedOverride !== null &&
    [...selectedOverride].sort().join(",") !== [...user.data.roles].sort().join(",");

  async function saveRoles() {
    setSaving(true);
    try {
      await apiPut<UserRolesOut>(`/api/users/${id}/roles`, { roles: selected });
      await queryClient.invalidateQueries({ queryKey: ["user", id] });
      await queryClient.invalidateQueries({ queryKey: ["users"] });
      await queryClient.invalidateQueries({ queryKey: ["roles"] });
      setSelectedOverride(null);
      toast.success("Jawatan pengguna dikemas kini.");
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Gagal menyimpan jawatan.");
    } finally {
      setSaving(false);
    }
  }

  async function runAction(action: UserAction) {
    setBusy(true);
    try {
      const result = await apiPost<ActionOut>(`/api/users/${id}/actions/${action}`);
      await queryClient.invalidateQueries({ queryKey: ["user", id] });
      await queryClient.invalidateQueries({ queryKey: ["users"] });
      toast.success(result.message ?? "Tindakan selesai.");
    } finally {
      setBusy(false);
    }
  }

  async function runDirect(action: UserAction) {
    try {
      await runAction(action);
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Tindakan gagal.");
    }
  }

  if (user.isLoading) {
    return (
      <Page>
        <BackLink href="/pengguna">Kembali ke pengguna</BackLink>
        <Skeleton style={{ height: 36, width: 260 }} />
        <div className="iam-grid-2">
          <Skeleton style={{ height: 300 }} />
          <Skeleton style={{ height: 300 }} />
        </div>
      </Page>
    );
  }

  if (user.isError || !user.data) {
    return (
      <Page>
        <BackLink href="/pengguna">Kembali ke pengguna</BackLink>
        <div className="iam-alert iam-alert--danger">
          {user.error instanceof Error ? user.error.message : "Pengguna tidak dijumpai."}
        </div>
      </Page>
    );
  }

  const data = user.data;
  const active = data.state === "USER_STATE_ACTIVE";
  const locked = data.state === "USER_STATE_LOCKED";
  const dialog = confirmAction ? actionCopy(confirmAction) : null;

  return (
    <Page>
      <BackLink href="/pengguna">Kembali ke pengguna</BackLink>

      <PageHeader
        eyebrow="Profil pengguna"
        title={data.displayName}
        description={data.email || data.loginName}
        actions={
          <>
            <StateBadge state={data.state} />
            <button
              type="button"
              className="iam-btn iam-btn--ghost"
              onClick={() => void runDirect("reset_password")}
              disabled={busy}
            >
              <KeyRound size={15} /> Tetapan semula kata laluan
            </button>
          </>
        }
      />

      <div className="iam-grid-2">
        <div className="iam-stack">
          <SectionCard
            title="Jawatan"
            description="Jawatan menentukan aplikasi yang boleh digunakan."
            actions={
              <>
                <Badge tone="muted">{selected.length} dipilih</Badge>
                <button
                  type="button"
                  className="iam-btn iam-btn--primary iam-btn--sm"
                  onClick={() => void saveRoles()}
                  disabled={!dirty || saving}
                >
                  <Save size={13} /> {saving ? "Menyimpan…" : "Simpan"}
                </button>
              </>
            }
          >
            {roles.isLoading ? (
              <div className="iam-stack">
                <Skeleton style={{ height: 52 }} />
                <Skeleton style={{ height: 52 }} />
                <Skeleton style={{ height: 52 }} />
              </div>
            ) : (
              <RolePicker
                roles={roleList}
                value={selected}
                onChange={setSelectedOverride}
                idPrefix={`user-${id}-role`}
                disabled={saving}
                lockedKeys={canAssignSuperAdmin ? [] : ["super_admin"]}
              />
            )}
            <p className="iam-hint" style={{ marginTop: 10 }}>
              Perubahan digunakan pada log masuk seterusnya. Jawatan yang belum tersedia
              tidak boleh dipilih.
            </p>
          </SectionCard>

          {canAssignSuperAdmin ? (
            <SectionCard
              title="Akses aplikasi"
              description="Aplikasi yang boleh digunakan berdasarkan jawatan."
            >
              {data.apps.length === 0 ? (
                <EmptyState
                  icon={<AppWindow size={18} />}
                  title="Belum ada aplikasi didaftarkan"
                  body="Aplikasi yang didaftarkan akan muncul di sini."
                  action={
                    <Link href="/aplikasi" className="iam-btn iam-btn--ghost iam-btn--sm">
                      Lihat aplikasi
                    </Link>
                  }
                />
              ) : (
                <div className="iam-access-list">
                  {data.apps.map((app) => {
                    const configured = app.allowedRoleKeys.length > 0;
                    return (
                      <div className="iam-access-row" key={app.appId}>
                        <div className="iam-access-main">
                          <div className="iam-row">
                            <strong>{app.appName}</strong>
                            {app.isConsole ? <Badge tone="gold">Konsol</Badge> : null}
                          </div>
                          <div className="iam-access-roles">
                            {configured ? (
                              app.allowedRoleKeys.map((key) => (
                                <RoleChip
                                  key={key}
                                  role={key}
                                  label={roleName(key, roleList)}
                                />
                              ))
                            ) : (
                              <span className="iam-muted iam-small">
                                Belum disediakan
                              </span>
                            )}
                          </div>
                          {app.matchedRoleKeys.length > 0 ? (
                            <span className="iam-small iam-muted">
                              Sepadan: {app.matchedRoleKeys.map((key) => roleName(key, roleList)).join(", ")}
                            </span>
                          ) : null}
                        </div>
                        <Badge
                          tone={app.hasAccess ? "green" : configured ? "muted" : "gold"}
                        >
                          {app.hasAccess
                            ? "Boleh masuk"
                            : configured
                              ? "Tiada akses"
                              : "Belum dikonfigurasi"}
                        </Badge>
                      </div>
                    );
                  })}
                </div>
              )}
            </SectionCard>
          ) : null}
        </div>

        <div className="iam-stack">
          <SectionCard title="Profil">
            <div className="iam-row" style={{ marginBottom: 16 }}>
              <Avatar name={data.displayName} size={46} />
              <div>
                <strong>{data.displayName}</strong>
                <div className="iam-small iam-muted">{data.email || "Tiada e-mel"}</div>
              </div>
            </div>
            <dl className="iam-detail-grid">
              <div className="iam-detail-item">
                <dt>Status</dt>
                <dd>
                  <StateBadge state={data.state} />
                </dd>
              </div>
              <div className="iam-detail-item">
                <dt>Dicipta</dt>
                <dd>{formatDate(data.createdAt)}</dd>
              </div>
              <div className="iam-detail-item">
                <dt>Jawatan</dt>
                <dd>{data.roles.length} jawatan</dd>
              </div>
            </dl>
          </SectionCard>

          <SectionCard
            title="Tindakan akaun"
            description="Perubahan ini memberi kesan kepada semua aplikasi."
          >
            <div className="iam-stack">
              <button
                type="button"
                className="iam-btn iam-btn--ghost"
                style={{ justifyContent: "flex-start" }}
                onClick={() => setConfirmAction(locked ? "unlock" : "lock")}
                disabled={busy}
              >
                {locked ? <Unlock size={15} /> : <Lock size={15} />}
                {locked ? "Buka kunci akaun" : "Kunci akaun"}
              </button>
              <button
                type="button"
                className={active ? "iam-btn iam-btn--danger" : "iam-btn iam-btn--ghost"}
                style={{ justifyContent: "flex-start" }}
                onClick={() => setConfirmAction(active ? "deactivate" : "reactivate")}
                disabled={busy}
              >
                {active ? <UserX size={15} /> : <RotateCcw size={15} />}
                {active ? "Nyahaktifkan akaun" : "Aktifkan semula akaun"}
              </button>
            </div>
            <div className="iam-alert iam-alert--info" style={{ marginTop: 14 }}>
              <ShieldCheck size={16} />
              <div className="iam-alert-body">
                <strong>Log masuk dikawal MITS Account</strong>
                <span>
                  Menyahaktifkan pengguna menghalang log masuk ke semua aplikasi. Untuk
                  menarik akses kepada satu aplikasi sahaja, tarik balik jawatannya.
                </span>
              </div>
            </div>
          </SectionCard>
        </div>
      </div>

      <ConfirmDialog
        open={confirmAction !== null}
        onOpenChange={(open) => {
          if (!open) setConfirmAction(null);
        }}
        title={dialog?.title ?? "Sahkan"}
        description={dialog?.description}
        confirmLabel={dialog?.confirmLabel}
        destructive={dialog?.destructive}
        onConfirm={async () => {
          if (!confirmAction) return;
          try {
            await runAction(confirmAction);
            toast.success("Status pengguna dikemas kini.");
          } catch (cause) {
            toast.error(cause instanceof Error ? cause.message : "Tindakan gagal.");
          }
        }}
      />
    </Page>
  );
}
