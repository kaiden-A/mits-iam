"use client";

import { useQueryClient } from "@tanstack/react-query";
import { AppWindow, Save, ShieldCheck, Terminal } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import { CopyButton } from "@/components/CopyButton";
import { RolePicker } from "@/components/RolePicker";
import { Badge, RoleChip, Skeleton } from "@/components/ui/bits";
import { BackLink, Page, PageHeader } from "@/components/ui/page";
import { apiPatch } from "@/lib/api-client";
import { appStatusLabel, formatDateTime, roleName } from "@/lib/format";
import { useApp, useAppSetup, useMe, useRoles } from "@/lib/queries";
import type { App } from "@/lib/types";

type Tab = "ringkasan" | "jawatan" | "persediaan";

export default function AppDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const app = useApp(id);
  const me = useMe();
  const canManage = Boolean(me.data?.isSuperAdmin);
  const setup = useAppSetup(id, canManage);
  const roles = useRoles();
  const queryClient = useQueryClient();

  const [tab, setTab] = useState<Tab>("ringkasan");
  const [selectedOverride, setSelectedOverride] = useState<string[] | null>(null);
  const [assignableOverride, setAssignableOverride] = useState<string[] | null>(null);
  const [delegatorOverride, setDelegatorOverride] = useState<string[] | null>(null);
  const [saving, setSaving] = useState(false);

  const roleList = roles.data?.roles ?? [];
  const selected = selectedOverride ?? app.data?.allowedRoleKeys ?? [];
  const assignable = assignableOverride ?? app.data?.assignableRoleKeys ?? [];
  const delegator = delegatorOverride ?? app.data?.delegatorRoleKeys ?? [];

  const sameSet = (left: string[], right: string[]) =>
    [...left].sort().join(",") === [...right].sort().join(",");

  async function saveRoles() {
    if (!app.data) return;
    setSaving(true);
    try {
      await apiPatch<App>(`/api/apps/${id}`, {
        allowedRoleKeys: selected,
        assignableRoleKeys: assignable,
        delegatorRoleKeys: delegator,
      });
      await queryClient.invalidateQueries({ queryKey: ["app", id] });
      await queryClient.invalidateQueries({ queryKey: ["apps"] });
      await queryClient.invalidateQueries({ queryKey: ["roles"] });
      setSelectedOverride(null);
      setAssignableOverride(null);
      setDelegatorOverride(null);
      toast.success("Jawatan aplikasi dikemas kini.");
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Gagal menyimpan jawatan.");
    } finally {
      setSaving(false);
    }
  }

  if (app.isLoading) {
    return (
      <Page>
        <BackLink href="/aplikasi">Kembali ke aplikasi</BackLink>
        <Skeleton style={{ height: 34, width: 280 }} />
        <Skeleton style={{ height: 320 }} />
      </Page>
    );
  }

  if (app.isError || !app.data) {
    return (
      <Page>
        <BackLink href="/aplikasi">Kembali ke aplikasi</BackLink>
        <div className="iam-alert iam-alert--danger">
          {app.error instanceof Error ? app.error.message : "Aplikasi tidak dijumpai."}
        </div>
      </Page>
    );
  }

  const data = app.data;
  const dirty =
    (selectedOverride !== null && !sameSet(selectedOverride, data.allowedRoleKeys ?? [])) ||
    (assignableOverride !== null &&
      !sameSet(assignableOverride, data.assignableRoleKeys ?? [])) ||
    (delegatorOverride !== null &&
      !sameSet(delegatorOverride, data.delegatorRoleKeys ?? []));

  const readOnlyChips = (keys: string[]) =>
    keys.length === 0 ? (
      <Badge tone="gold">Belum disediakan</Badge>
    ) : (
      keys.map((key) => <RoleChip key={key} role={key} label={roleName(key, roleList)} />)
    );
  const sample = `const roles = claims["urn:zitadel:iam:org:project:roles"] ?? {};
const allowed = (process.env.ALLOWED_ROLES ?? "").split(",").filter(Boolean);
const canEnter = allowed.some((role) => role in roles);
if (!canEnter) deny();`;

  const tabs: { key: Tab; label: string }[] = [
    { key: "ringkasan", label: "Ringkasan" },
    { key: "jawatan", label: "Jawatan" },
    ...(canManage
      ? [{ key: "persediaan" as Tab, label: "Persediaan pembangun" }]
      : []),
  ];

  return (
    <Page>
      <BackLink href="/aplikasi">Kembali ke aplikasi</BackLink>

      <PageHeader
        eyebrow="Aplikasi"
        title={data.name}
        description={data.description || "Aplikasi MITS."}
        actions={
          <>
            {data.isConsole ? <Badge tone="gold">Aplikasi konsol</Badge> : null}
            <Badge tone={data.status === "active" ? "green" : "muted"}>
              {appStatusLabel(data.status)}
            </Badge>
          </>
        }
      />

      <div className="iam-card" style={{ overflow: "visible" }}>
        <div className="iam-tabs">
          {tabs.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`iam-tab${tab === item.key ? " is-active" : ""}`}
              onClick={() => setTab(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="iam-card-body">
          {tab === "ringkasan" ? (
            <div className="iam-stack" style={{ gap: 18 }}>
              <dl className="iam-detail-grid">
                <div className="iam-detail-item">
                  <dt>Status</dt>
                  <dd>{appStatusLabel(data.status)}</dd>
                </div>
                <div className="iam-detail-item">
                  <dt>Dikemas kini</dt>
                  <dd>{formatDateTime(data.updatedAt)}</dd>
                </div>
                <div className="iam-detail-item">
                  <dt>Jawatan</dt>
                  <dd>{data.allowedRoleKeys.length} jawatan</dd>
                </div>
                <div className="iam-detail-item">
                  <dt>Pengurusan jawatan</dt>
                  <dd>
                    {(data.assignableRoleKeys ?? []).length === 0
                      ? "Tidak aktif"
                      : `${(data.assignableRoleKeys ?? []).length} jawatan boleh diberikan`}
                  </dd>
                </div>
              </dl>

              <div className="iam-alert iam-alert--info">
                <ShieldCheck size={16} />
                <div className="iam-alert-body">
                  <strong>Jawatan diterima</strong>
                  <span>
                    {data.allowedRoleKeys.length === 0
                      ? "Belum disediakan. Aplikasi ini belum membenarkan sesiapa."
                      : data.allowedRoleKeys
                          .map((key) => roleName(key, roleList))
                          .join(", ")}
                  </span>
                  {canManage ? (
                    <div className="iam-alert-actions">
                      <button
                        type="button"
                        className="iam-link iam-small"
                        style={{ background: "none", border: "none", padding: 0 }}
                        onClick={() => setTab("jawatan")}
                      >
                        Kemas kini jawatan
                      </button>
                    </div>
                  ) : null}
                </div>
              </div>
            </div>
          ) : null}

          {tab === "jawatan" ? (
            <div className="iam-stack" style={{ gap: 22 }}>
              {canManage ? (
                <div className="iam-row iam-row--between">
                  <p className="iam-hint" style={{ maxWidth: 620 }}>
                    Tiga senarai di bawah menentukan siapa boleh masuk, jawatan apa
                    yang aplikasi boleh berikan, dan siapa yang boleh memberikannya.
                  </p>
                  <button
                    type="button"
                    className="iam-btn iam-btn--primary iam-btn--sm"
                    onClick={() => void saveRoles()}
                    disabled={!dirty || saving}
                  >
                    <Save size={13} /> {saving ? "Menyimpan…" : "Simpan"}
                  </button>
                </div>
              ) : null}

              <section className="iam-stack iam-stack--sm">
                <div>
                  <p className="iam-section-label">Jawatan yang diterima</p>
                  <p className="iam-hint" style={{ maxWidth: 620 }}>
                    Pengguna yang mempunyai salah satu jawatan ini boleh menggunakan
                    aplikasi.
                  </p>
                </div>
                {canManage ? (
                  <RolePicker
                    roles={roleList}
                    value={selected}
                    onChange={setSelectedOverride}
                    idPrefix={`app-${id}-allowed`}
                    disabled={saving}
                  />
                ) : (
                  <div className="iam-chip-row">{readOnlyChips(data.allowedRoleKeys ?? [])}</div>
                )}
              </section>

              <section className="iam-stack iam-stack--sm">
                <div>
                  <p className="iam-section-label">Jawatan yang boleh diberikan</p>
                  <p className="iam-hint" style={{ maxWidth: 620 }}>
                    Aplikasi boleh menambah atau menarik balik jawatan ini untuk
                    kakitangan. Biarkan kosong kalau aplikasi tidak mengurus jawatan.
                  </p>
                </div>
                {canManage ? (
                  <RolePicker
                    roles={roleList}
                    value={assignable}
                    onChange={setAssignableOverride}
                    idPrefix={`app-${id}-assignable`}
                    disabled={saving}
                  />
                ) : (
                  <div className="iam-chip-row">
                    {readOnlyChips(data.assignableRoleKeys ?? [])}
                  </div>
                )}
              </section>

              <section className="iam-stack iam-stack--sm">
                <div>
                  <p className="iam-section-label">Hanya pemegang jawatan ini boleh mengurus</p>
                  <p className="iam-hint" style={{ maxWidth: 620 }}>
                    Jawatan yang mesti dipegang oleh orang yang menekan butang di dalam
                    aplikasi. Jawatan pentadbir tidak boleh dipilih di sini.
                  </p>
                </div>
                {canManage ? (
                  <RolePicker
                    roles={roleList}
                    value={delegator}
                    onChange={setDelegatorOverride}
                    idPrefix={`app-${id}-delegator`}
                    disabled={saving}
                  />
                ) : (
                  <div className="iam-chip-row">
                    {readOnlyChips(data.delegatorRoleKeys ?? [])}
                  </div>
                )}
              </section>

              {(data.assignableRoleKeys ?? []).length > 0 ? (
                <div className="iam-alert iam-alert--info">
                  <ShieldCheck size={16} />
                  <div className="iam-alert-body">
                    <strong>Aplikasi ini boleh mengubah jawatan</strong>
                    <span>
                      Aplikasi boleh memberikan {(data.assignableRoleKeys ?? [])
                        .map((key) => roleName(key, roleList))
                        .join(", ")}{" "}
                      kepada kakitangan. Setiap perubahan direkodkan dalam Aktiviti
                      dengan nama orang yang melakukannya.
                    </span>
                  </div>
                </div>
              ) : null}

              {!canManage ? (
                <p className="iam-hint">Hanya pentadbir sistem boleh mengubah jawatan aplikasi.</p>
              ) : null}
            </div>
          ) : null}

          {tab === "persediaan" && canManage ? (
            <div className="iam-stack" style={{ gap: 18 }}>
              <div>
                <p className="iam-section-label">Untuk pembangun aplikasi</p>
                <p className="iam-hint">
                  Maklumat ini digunakan untuk menyambungkan aplikasi ke MITS Account.
                </p>
              </div>

              {setup.isLoading ? (
                <Skeleton style={{ height: 160 }} />
              ) : setup.isError || !setup.data ? (
                <div className="iam-alert iam-alert--danger">
                  {setup.error instanceof Error
                    ? setup.error.message
                    : "Gagal memuatkan persediaan."}
                </div>
              ) : (
                <>
                  <div className="iam-code-wrap">
                    <pre className="iam-code">{setup.data.env}</pre>
                    <CopyButton value={setup.data.env} />
                  </div>

                  <dl className="iam-detail-grid">
                    <div className="iam-detail-item">
                      <dt>Client ID</dt>
                      <dd className="iam-mono">{data.clientId}</dd>
                    </div>
                    <div className="iam-detail-item">
                      <dt>ID aplikasi</dt>
                      <dd className="iam-mono">{data.zitadelAppId}</dd>
                    </div>
                    <div className="iam-detail-item">
                      <dt>URL callback</dt>
                      <dd className="iam-mono">{setup.data.callbackUrl || "—"}</dd>
                    </div>
                    <div className="iam-detail-item">
                      <dt>URL selepas log keluar</dt>
                      <dd className="iam-mono">{setup.data.postLogoutUrl || "—"}</dd>
                    </div>
                    <div className="iam-detail-item">
                      <dt>Claim jawatan</dt>
                      <dd className="iam-mono">{setup.data.roleClaim}</dd>
                    </div>
                    <div className="iam-detail-item">
                      <dt>Jawatan diterima</dt>
                      <dd>
                        {setup.data.allowedRoles.length === 0 ? (
                          <Badge tone="gold">Belum disediakan</Badge>
                        ) : (
                          setup.data.allowedRoles.join(", ")
                        )}
                      </dd>
                    </div>
                  </dl>

                  <div>
                    <p className="iam-section-label">Semakan dalam aplikasi</p>
                    <div className="iam-code-wrap">
                      <pre className="iam-code">{sample}</pre>
                      <CopyButton value={sample} />
                    </div>
                  </div>

                  <ul className="iam-stack iam-stack--sm" style={{ paddingLeft: 18 }}>
                    {setup.data.notes.map((note) => (
                      <li key={note} className="iam-hint">
                        {note}
                      </li>
                    ))}
                  </ul>

                  <div className="iam-alert iam-alert--info">
                    <Terminal size={16} />
                    <div className="iam-alert-body">
                      <strong>Perubahan jawatan bukan sihir</strong>
                      <span>
                        Salin <span className="iam-mono">ALLOWED_ROLES</span> ke aplikasi dan
                        deploy semula. Perubahan jawatan pengguna digunakan pada log masuk
                        seterusnya.
                      </span>
                    </div>
                  </div>
                </>
              )}
            </div>
          ) : null}
        </div>
      </div>

      <div className="iam-row iam-row--between">
        <Link href="/aplikasi" className="iam-btn iam-btn--ghost">
          <AppWindow size={15} /> Semua aplikasi
        </Link>
      </div>
    </Page>
  );
}
