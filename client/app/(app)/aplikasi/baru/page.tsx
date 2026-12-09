"use client";

import { useRouter } from "next/navigation";
import { AppWindow, ArrowLeft, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";

import { RolePicker } from "@/components/RolePicker";
import { Badge, Skeleton } from "@/components/ui/bits";
import { BackLink, Page, PageHeader, SectionCard } from "@/components/ui/page";
import { apiPost } from "@/lib/api-client";
import { useRoles } from "@/lib/queries";
import type { App } from "@/lib/types";

function lines(value: string): string[] {
  return value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

export default function NewAppPage() {
  const router = useRouter();
  const roles = useRoles();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [redirects, setRedirects] = useState("");
  const [postLogout, setPostLogout] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const roleList = roles.data?.roles ?? [];

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const app = await apiPost<App>("/api/apps", {
        name: name.trim(),
        description: description.trim(),
        redirectUris: lines(redirects),
        postLogoutRedirectUris: lines(postLogout),
        allowedRoleKeys: selected,
        assignableRoleKeys: [],
        delegatorRoleKeys: [],
      });
      toast.success("Aplikasi didaftarkan. Salin persediaan ke aplikasi tersebut.");
      router.push(`/aplikasi/${app.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Gagal mendaftarkan aplikasi.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Page>
      <BackLink href="/aplikasi">Kembali ke aplikasi</BackLink>
      <PageHeader
        eyebrow="Aplikasi baharu"
        title="Daftar aplikasi"
        description="Aplikasi baharu untuk MITS."
      />

      <form onSubmit={(event) => void submit(event)} className="iam-grid-2">
        <div className="iam-stack">
          <SectionCard title="Maklumat aplikasi">
            <div className="iam-form">
              <div className="iam-field">
                <label className="iam-label" htmlFor="appName">
                  Nama aplikasi
                </label>
                <input
                  id="appName"
                  className="iam-input"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  required
                  maxLength={200}
                  placeholder="Sistem Tempahan Bilik"
                />
              </div>
              <div className="iam-field">
                <label className="iam-label" htmlFor="appDescription">
                  Deskripsi <span className="iam-optional">(pilihan)</span>
                </label>
                <textarea
                  id="appDescription"
                  className="iam-textarea"
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  maxLength={400}
                  placeholder="Untuk apa aplikasi ini dan siapa yang menggunakannya."
                />
              </div>
              <div className="iam-field">
                <label className="iam-label" htmlFor="redirects">
                  URL callback
                </label>
                <textarea
                  id="redirects"
                  className="iam-textarea iam-input--mono"
                  value={redirects}
                  onChange={(event) => setRedirects(event.target.value)}
                  required
                  placeholder={"http://localhost:3001/api/auth/callback\nhttps://tempahan.mitsai.edu.my/api/auth/callback"}
                />
                <p className="iam-hint">
                  Satu URL setiap baris. Gunakan HTTPS untuk aplikasi sebenar.
                </p>
              </div>
              <div className="iam-field">
                <label className="iam-label" htmlFor="postLogout">
                  URL selepas log keluar <span className="iam-optional">(pilihan)</span>
                </label>
                <textarea
                  id="postLogout"
                  className="iam-textarea iam-input--mono"
                  value={postLogout}
                  onChange={(event) => setPostLogout(event.target.value)}
                  placeholder={"http://localhost:3001/login\nhttps://tempahan.mitsai.edu.my/login"}
                />
              </div>
            </div>
          </SectionCard>

          <div className="iam-alert iam-alert--info">
            <ShieldCheck size={16} />
            <div className="iam-alert-body">
              <strong>Log masuk MITS Account</strong>
              <span>
                Aplikasi akan menggunakan log masuk MITS Account. Tiada kata laluan
                aplikasi diperlukan.
              </span>
            </div>
          </div>
        </div>

        <div className="iam-stack">
          <SectionCard
            title="Jawatan yang diterima"
            description="Pilih jawatan yang boleh menggunakan aplikasi ini."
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
                idPrefix="new-app-role"
                disabled={busy}
              />
            )}
            <p className="iam-hint" style={{ marginTop: 10 }}>
              Boleh diubah kemudian.
            </p>
          </SectionCard>

          {error ? (
            <div className="iam-alert iam-alert--danger" role="alert">
              {error}
            </div>
          ) : null}

          <div className="iam-row iam-row--between">
            <Link href="/aplikasi" className="iam-btn iam-btn--ghost">
              <ArrowLeft size={15} /> Batal
            </Link>
            <button type="submit" className="iam-btn iam-btn--primary" disabled={busy}>
              <AppWindow size={15} />
              {busy ? "Mendaftar…" : "Daftar aplikasi"}
            </button>
          </div>
        </div>
      </form>
    </Page>
  );
}
