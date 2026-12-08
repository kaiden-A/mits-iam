"use client";

import { useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Badge, EmptyState, Skeleton } from "@/components/ui/bits";
import { ConfirmDialog } from "@/components/ui/confirm";
import {
  Dialog,
  DialogBody,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiDelete, apiPost } from "@/lib/api-client";
import { slugifyKey } from "@/lib/format";
import { useRoles, useMe } from "@/lib/queries";
import type { Role, RoleCreateResult, RoleSyncResult } from "@/lib/types";

export default function RolesPage() {
  const roles = useRoles();
  const me = useMe();
  const canManage = Boolean(me.data?.isSuperAdmin);
  const queryClient = useQueryClient();

  const [open, setOpen] = useState(false);
  const [displayName, setDisplayName] = useState("");
  const [key, setKey] = useState("");
  const [group, setGroup] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warning, setWarning] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Role | null>(null);

  const roleList = roles.data?.roles ?? [];
  const grantWarning = roles.data?.grantWarning ?? warning;

  function resetForm() {
    setDisplayName("");
    setKey("");
    setGroup("");
    setDescription("");
    setError(null);
  }

  function onNameChange(value: string) {
    setDisplayName(value);
    setKey(slugifyKey(value));
  }

  async function createRole(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      roleList.some(
        (role) => role.displayName.toLowerCase() === displayName.trim().toLowerCase(),
      )
    ) {
      setError("Jawatan itu sudah wujud.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const result = await apiPost<RoleCreateResult>("/api/roles", {
        key: key.trim(),
        displayName: displayName.trim(),
        group: group.trim(),
        description: description.trim(),
      });
      if (result.warning) {
        toast.warning(result.warning);
        setWarning(result.warning);
      } else {
        toast.success("Jawatan dicipta.");
        setWarning(null);
      }
      setOpen(false);
      resetForm();
      await queryClient.invalidateQueries({ queryKey: ["roles"] });
      await queryClient.invalidateQueries({ queryKey: ["apps"] });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Gagal mencipta jawatan.");
    } finally {
      setBusy(false);
    }
  }

  async function syncGrant() {
    setBusy(true);
    try {
      const result = await apiPost<RoleSyncResult>("/api/roles/sync-grant");
      if (result.warning) {
        toast.warning(result.warning);
        setWarning(result.warning);
      } else {
        toast.success("Jawatan disegerakkan.");
        setWarning(null);
      }
      await queryClient.invalidateQueries({ queryKey: ["roles"] });
    } catch (cause) {
      toast.error(cause instanceof Error ? cause.message : "Gagal menyegerakkan jawatan.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteRole(role: Role) {
    await apiDelete(`/api/roles/${encodeURIComponent(role.key)}`);
    await queryClient.invalidateQueries({ queryKey: ["roles"] });
    await queryClient.invalidateQueries({ queryKey: ["apps"] });
    toast.success(`Jawatan ${role.displayName} dipadam.`);
  }

  return (
    <Page>
      <PageHeader
        eyebrow="Akses"
        title="Jawatan"
        description={
          canManage
            ? "Jawatan yang boleh diberikan kepada pengguna dan digunakan oleh aplikasi."
            : "Jawatan yang boleh diberikan kepada pengguna MITS."
        }
        actions={
          canManage ? (
            <>
              <button
                type="button"
                className="iam-btn iam-btn--ghost"
                onClick={() => void syncGrant()}
                disabled={busy}
              >
                <RefreshCw size={15} /> Segerakkan
              </button>
              <button
                type="button"
                className="iam-btn iam-btn--primary"
                onClick={() => setOpen(true)}
              >
                <Plus size={15} /> Tambah Jawatan
              </button>
            </>
          ) : null
        }
      />

      {grantWarning ? (
        <div className="iam-alert iam-alert--warning">
          <AlertTriangle size={16} />
          <div className="iam-alert-body">
            <strong>Jawatan belum lengkap</strong>
            <span>{grantWarning}</span>
            {canManage ? (
              <div className="iam-alert-actions">
                <button
                  type="button"
                  className="iam-btn iam-btn--ghost iam-btn--sm"
                  onClick={() => void syncGrant()}
                  disabled={busy}
                >
                  Cuba segerakkan
                </button>
              </div>
            ) : (
              <span className="iam-hint">Hubungi pentadbir sistem.</span>
            )}
          </div>
        </div>
      ) : null}

      {roles.isLoading ? (
        <div className="iam-grid-3">
          <Skeleton style={{ height: 150 }} />
          <Skeleton style={{ height: 150 }} />
          <Skeleton style={{ height: 150 }} />
        </div>
      ) : roles.isError ? (
        <div className="iam-alert iam-alert--danger">
          {roles.error instanceof Error ? roles.error.message : "Gagal memuatkan jawatan."}
        </div>
      ) : roleList.length === 0 ? (
        <SectionCard>
          <EmptyState
            icon={<ShieldCheck size={18} />}
            title="Belum ada jawatan"
            body={
              canManage
                ? "Tambah jawatan untuk digunakan oleh pengguna dan aplikasi."
                : "Jawatan akan muncul di sini selepas ditambah oleh Super Admin."
            }
            action={
              canManage ? (
                <button
                  type="button"
                  className="iam-btn iam-btn--primary iam-btn--sm"
                  onClick={() => setOpen(true)}
                >
                  <Plus size={14} /> Tambah Jawatan
                </button>
              ) : undefined
            }
          />
        </SectionCard>
      ) : (
        <div className="iam-grid-3">
          {roleList.map((role) => (
            <article className="iam-role-card" key={role.key}>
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
                {canManage ? (
                  <span>
                    <strong>{role.apps.length}</strong> aplikasi
                  </span>
                ) : null}
                {role.group ? <span>{role.group}</span> : null}
              </div>

              {role.description ? <p className="iam-hint">{role.description}</p> : null}

              {canManage ? (
                <div className="iam-chip-row">
                  {role.apps.length === 0 ? (
                    <span className="iam-hint">Belum digunakan oleh aplikasi.</span>
                  ) : (
                    role.apps.map((name) => (
                      <span className="iam-chip" key={name}>
                        {name}
                      </span>
                    ))
                  )}
                </div>
              ) : null}

              <div className="iam-role-actions" style={{ marginTop: "auto" }}>
                {canManage ? (
                  <>
                    <button
                      type="button"
                      className="iam-btn iam-btn--subtle iam-btn--sm"
                      onClick={() => setDeleteTarget(role)}
                      disabled={role.assignedUsers > 0}
                      title={
                        role.assignedUsers > 0
                          ? "Tarik balik jawatan daripada semua pengguna dahulu."
                          : "Padam jawatan"
                      }
                    >
                      <Trash2 size={13} /> Padam
                    </button>
                    {role.assignedUsers > 0 ? (
                      <span className="iam-hint">Masih diberikan kepada pengguna.</span>
                    ) : null}
                  </>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Tambah jawatan</DialogTitle>
            <DialogDescription>
              Jawatan baharu untuk pengguna dan aplikasi.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={(event) => void createRole(event)}>
            <DialogBody>
              <div className="iam-form">
                <div className="iam-field">
                  <label className="iam-label" htmlFor="roleName">
                    Nama paparan
                  </label>
                  <input
                    id="roleName"
                    className="iam-input"
                    value={displayName}
                    onChange={(event) => onNameChange(event.target.value)}
                    required
                    maxLength={120}
                    placeholder="Guru Disiplin"
                  />
                </div>
                <div className="iam-field">
                  <label className="iam-label" htmlFor="roleGroup">
                    Kumpulan <span className="iam-optional">(pilihan)</span>
                  </label>
                  <input
                    id="roleGroup"
                    className="iam-input"
                    value={group}
                    onChange={(event) => setGroup(event.target.value)}
                    maxLength={120}
                    placeholder="Jawatan"
                  />
                </div>
                <div className="iam-field">
                  <label className="iam-label" htmlFor="roleDescription">
                    Deskripsi <span className="iam-optional">(pilihan)</span>
                  </label>
                  <textarea
                    id="roleDescription"
                    className="iam-textarea"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    maxLength={400}
                  />
                </div>
                {error ? (
                  <div className="iam-alert iam-alert--danger" role="alert">
                    {error}
                  </div>
                ) : null}
              </div>
            </DialogBody>
            <DialogFooter>
              <button
                type="button"
                className="iam-btn iam-btn--ghost"
                onClick={() => setOpen(false)}
                disabled={busy}
              >
                Batal
              </button>
              <button type="submit" className="iam-btn iam-btn--primary" disabled={busy}>
                {busy ? "Mencipta…" : "Cipta jawatan"}
              </button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(value) => {
          if (!value) setDeleteTarget(null);
        }}
        title="Padam jawatan?"
        description={
          deleteTarget
            ? `Jawatan ${deleteTarget.displayName} akan dipadam. Tindakan ini tidak boleh dibatalkan.`
            : undefined
        }
        confirmLabel="Padam"
        destructive
        onConfirm={async () => {
          if (!deleteTarget) return;
          await deleteRole(deleteTarget);
          setDeleteTarget(null);
        }}
      />
    </Page>
  );
}
