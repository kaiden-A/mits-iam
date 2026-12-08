"use client";

import {
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  ShieldCheck,
  User,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import { Avatar, Badge, RoleChip, Skeleton } from "@/components/ui/bits";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiGet } from "@/lib/api-client";
import { roleName } from "@/lib/format";
import { useApps, useMe, useMeta, useRoles } from "@/lib/queries";
import type { Status } from "@/lib/types";

export default function SettingsPage() {
  const me = useMe();
  const meta = useMeta();
  const roles = useRoles();
  const canSeeApps = Boolean(me.data?.isSuperAdmin);
  const apps = useApps(canSeeApps);
  const [checking, setChecking] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);

  const roleList = roles.data?.roles ?? [];
  const warning = roles.data?.grantWarning ?? null;

  async function checkStatus() {
    setChecking(true);
    try {
      const result = await apiGet<Status>("/api/meta/status");
      setStatus(result);
      if (result.ok) toast.success(result.message);
      else toast.error(result.message);
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Semakan gagal.");
    } finally {
      setChecking(false);
    }
  }

  return (
    <Page>
      <PageHeader
        eyebrow="Akaun"
        title="Tetapan"
        description="Akaun dan akses anda."
        actions={
          <button
            type="button"
            className="iam-btn iam-btn--ghost"
            onClick={() => void checkStatus()}
            disabled={checking}
          >
            <RefreshCw size={15} /> {checking ? "Menyemak…" : "Semak sistem"}
          </button>
        }
      />

      <div className="iam-grid-2">
        <SectionCard
          title="Akaun saya"
          description="Akaun yang digunakan untuk log masuk."
          actions={
            <span className="iam-stat-icon">
              <User size={16} />
            </span>
          }
        >
          {me.data ? (
            <>
              <div className="iam-row" style={{ marginBottom: 14 }}>
                <Avatar name={me.data.name} size={44} />
                <div>
                  <strong>{me.data.name}</strong>
                  <div className="iam-small iam-muted">{me.data.email}</div>
                </div>
              </div>
              <div className="iam-chip-row">
                {me.data.roles.map((key) => (
                  <RoleChip key={key} role={key} label={roleName(key, roleList)} />
                ))}
              </div>
              <p className="iam-hint" style={{ marginTop: 12 }}>
                Log masuk melalui MITS Account.
              </p>
            </>
          ) : (
            <Skeleton style={{ height: 80 }} />
          )}
        </SectionCard>

        <SectionCard
          title="Jawatan konsol"
          description="Siapa yang boleh menggunakan MITS IAM."
          actions={
            <span className="iam-stat-icon iam-stat-icon--gold">
              <ShieldCheck size={16} />
            </span>
          }
        >
          <div className="iam-stack iam-stack--sm">
            <p className="iam-small">
              <strong>Super Admin</strong> — urus pengguna, jawatan dan aplikasi.
            </p>
            <p className="iam-small">
              <strong>Admin Sekolah</strong> — urus pengguna dan jawatan.
            </p>
            <p className="iam-small">
              <strong>Guru</strong> — tiada akses ke konsol.
            </p>
          </div>
        </SectionCard>
      </div>

      <SectionCard
        title="Status sistem"
        description="Semakan ringkas untuk memastikan log masuk dan data tersedia."
      >
        {meta.isLoading ? (
          <div className="iam-stack">
            <Skeleton style={{ height: 28 }} />
            <Skeleton style={{ height: 28 }} />
          </div>
        ) : meta.isError || !meta.data ? (
          <div className="iam-alert iam-alert--danger">
            {meta.error instanceof Error ? meta.error.message : "Status tidak tersedia."}
          </div>
        ) : (
          <div className="iam-stack">
            <div className="iam-row iam-row--between">
              <span className="iam-small">Log masuk</span>
              <Badge tone={meta.data.botCanReadProject ? "green" : "danger"}>
                {meta.data.botCanReadProject ? "Berfungsi" : "Perlu semakan"}
              </Badge>
            </div>
            {canSeeApps ? (
              <div className="iam-row iam-row--between">
                <span className="iam-small">Aplikasi</span>
                <span className="iam-small">
                  {apps.data ? `${apps.data.apps.length} aplikasi` : "—"}
                </span>
              </div>
            ) : null}
            <div className="iam-row iam-row--between">
              <span className="iam-small">Jawatan</span>
              <span className="iam-small">
                {roles.data ? `${roles.data.roles.length} jawatan` : "—"}
              </span>
            </div>
            {status ? (
              <>
                <div className="iam-divider" />
                <div className="iam-row">
                  {status.ok ? (
                    <CheckCircle2 size={16} />
                  ) : (
                    <AlertTriangle size={16} />
                  )}
                  <span className="iam-small">{status.message}</span>
                </div>
              </>
            ) : null}
            {warning ? (
              <div className="iam-alert iam-alert--warning">
                <AlertTriangle size={16} />
                <div className="iam-alert-body">
                  <strong>Jawatan belum lengkap</strong>
                  <span>{warning}</span>
                  <div className="iam-alert-actions">
                    <Link href="/jawatan" className="iam-link iam-small">
                      Lihat jawatan
                    </Link>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        )}
      </SectionCard>
    </Page>
  );
}
