"use client";

import { useRouter } from "next/navigation";
import { ArrowLeft, UserPlus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import { RolePicker } from "@/components/RolePicker";
import { Badge, Skeleton } from "@/components/ui/bits";
import { BackLink, Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiPost } from "@/lib/api-client";
import { useMe, useRoles } from "@/lib/queries";
import type { User } from "@/lib/types";

export default function NewUserPage() {
  const router = useRouter();
  const roles = useRoles();
  const me = useMe();
  const canAssignSuperAdmin = Boolean(me.data?.isSuperAdmin);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const roleList = roles.data?.roles ?? [];

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const user = await apiPost<User>("/api/users", {
        name: name.trim(),
        email: email.trim(),
        roles: selected,
      });
      toast.success("Pengguna dicipta.");
      router.push(`/pengguna/${user.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Gagal mencipta pengguna.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Page>
      <BackLink href="/pengguna">Kembali ke pengguna</BackLink>
      <PageHeader
        eyebrow="Pengguna baharu"
        title="Tambah guru atau pentadbir"
        description="Akaun pengguna disimpan dalam MITS Account."
      />

      <form onSubmit={(event) => void submit(event)} className="iam-grid-2">
        <SectionCard title="Maklumat pengguna" description="Nama dan e-mel rasmi MITS.">
          <div className="iam-form">
            <div className="iam-field">
              <label className="iam-label" htmlFor="name">
                Nama
              </label>
              <input
                id="name"
                className="iam-input"
                value={name}
                onChange={(event) => setName(event.target.value)}
                required
                maxLength={200}
                autoComplete="name"
                placeholder="Nama penuh"
              />
            </div>
            <div className="iam-field">
              <label className="iam-label" htmlFor="email">
                E-mel
              </label>
              <input
                id="email"
                className="iam-input"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
                autoComplete="email"
                placeholder="nama@mits.edu.my"
              />
              <p className="iam-hint">E-mel untuk log masuk MITS Account.</p>
            </div>
          </div>
        </SectionCard>

        <div className="iam-stack">
          <SectionCard
            title="Jawatan"
            description="Pilih jawatan untuk pengguna ini."
            actions={<Badge tone="muted">{selected.length} dipilih</Badge>}
          >
            {roles.isLoading ? (
              <div className="iam-stack">
                <Skeleton style={{ height: 52 }} />
                <Skeleton style={{ height: 52 }} />
              </div>
            ) : (
              <RolePicker
                roles={roleList}
                value={selected}
                onChange={setSelected}
                idPrefix="new-user-role"
                disabled={busy}
                lockedKeys={canAssignSuperAdmin ? [] : ["super_admin"]}
              />
            )}
            <p className="iam-hint" style={{ marginTop: 10 }}>
              Jawatan yang belum tersedia tidak boleh dipilih.
            </p>
          </SectionCard>

          {error ? (
            <div className="iam-alert iam-alert--danger" role="alert">
              {error}
            </div>
          ) : null}

          <div className="iam-row iam-row--between">
            <Link href="/pengguna" className="iam-btn iam-btn--ghost">
              <ArrowLeft size={15} /> Batal
            </Link>
            <button type="submit" className="iam-btn iam-btn--primary" disabled={busy}>
              <UserPlus size={15} />
              {busy ? "Mencipta…" : "Cipta pengguna"}
            </button>
          </div>
        </div>
      </form>
    </Page>
  );
}
