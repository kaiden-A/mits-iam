"use client";

import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Plus,
  Search,
  Users as UsersIcon,
} from "lucide-react";
import Link from "next/link";
import { useDeferredValue, useState } from "react";

import {
  Avatar,
  Badge,
  EmptyState,
  RoleChip,
  Skeleton,
  StateBadge,
} from "@/components/ui/bits";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { roleName } from "@/lib/format";
import { useMe, useRoles, useUsers } from "@/lib/queries";

const LIMIT = 20;

export default function UsersPage() {
  const [q, setQ] = useState("");
  const deferredQ = useDeferredValue(q);
  const [offset, setOffset] = useState(0);
  const users = useUsers(deferredQ, offset, LIMIT);
  const roles = useRoles();
  const me = useMe();
  const canSeeApps = Boolean(me.data?.isSuperAdmin);
  const roleList = roles.data?.roles ?? [];

  const total = users.data?.total ?? 0;
  const from = total === 0 ? 0 : offset + 1;
  const to = Math.min(offset + LIMIT, total);

  return (
    <Page>
      <PageHeader
        eyebrow="Direktori"
        title="Pengguna"
        description="Guru dan pentadbir MITS."
        actions={
          <Link className="iam-btn iam-btn--primary" href="/pengguna/baru">
            <Plus size={15} /> Tambah Pengguna
          </Link>
        }
      />

      <SectionCard flush>
        <div
          style={{
            padding: "14px 16px",
            borderBottom: "1px solid var(--line)",
            display: "flex",
            gap: 12,
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
          }}
        >
          <div style={{ position: "relative", flex: 1, minWidth: 220, maxWidth: 420 }}>
            <Search
              size={15}
              style={{
                position: "absolute",
                left: 10,
                top: "50%",
                transform: "translateY(-50%)",
                color: "var(--muted)",
              }}
            />
            <input
              className="iam-input"
              style={{ paddingLeft: 32 }}
              value={q}
              onChange={(event) => {
                setQ(event.target.value);
                setOffset(0);
              }}
              placeholder="Cari nama atau e-mel…"
              aria-label="Cari pengguna"
            />
          </div>
          <span className="iam-small iam-muted">
            {users.isFetching ? "Menyegarkan…" : `${total} pengguna`}
          </span>
        </div>

        {users.isLoading ? (
          <div style={{ padding: 20 }} className="iam-stack">
            <Skeleton style={{ height: 46 }} />
            <Skeleton style={{ height: 46 }} />
            <Skeleton style={{ height: 46 }} />
            <Skeleton style={{ height: 46 }} />
          </div>
        ) : users.isError ? (
          <div style={{ padding: 20 }}>
            <div className="iam-alert iam-alert--danger">
              {users.error instanceof Error ? users.error.message : "Gagal memuatkan pengguna."}
            </div>
          </div>
        ) : (users.data?.users.length ?? 0) === 0 ? (
          <EmptyState
            icon={<UsersIcon size={18} />}
            title={deferredQ ? "Tiada pengguna ditemui" : "Belum ada pengguna"}
            body={
              deferredQ
                ? "Cuba kata kunci lain, atau cari menggunakan alamat e-mel penuh."
                : "Tambah guru atau pentadbir pertama ke MITS."
            }
            action={
              !deferredQ ? (
                <Link href="/pengguna/baru" className="iam-btn iam-btn--primary iam-btn--sm">
                  <Plus size={14} /> Tambah Pengguna
                </Link>
              ) : undefined
            }
          />
        ) : (
          <>
            <div className="iam-table-wrap">
              <table className="iam-table">
                <thead>
                  <tr>
                    <th>Pengguna</th>
                    <th>Status</th>
                    <th>Jawatan</th>
                    {canSeeApps ? <th>Akses aplikasi</th> : null}
                    <th aria-label="Tindakan" />
                  </tr>
                </thead>
                <tbody>
                  {users.data?.users.map((user) => {
                    const accessCount = user.apps.filter(
                      (app) => app.hasAccess && !app.isConsole,
                    ).length;
                    return (
                      <tr key={user.id}>
                        <td>
                          <div className="iam-cell-main">
                            <Avatar name={user.displayName} size={32} />
                            <div style={{ minWidth: 0 }}>
                              <strong>{user.displayName}</strong>
                              <span>{user.email || user.loginName}</span>
                            </div>
                          </div>
                        </td>
                        <td>
                          <StateBadge state={user.state} />
                        </td>
                        <td>
                          <div className="iam-chip-row">
                            {user.roles.length === 0 ? (
                              <span className="iam-muted iam-small">Tiada</span>
                            ) : (
                              user.roles.map((key) => (
                                <RoleChip
                                  key={key}
                                  role={key}
                                  label={roleName(key, roleList)}
                                />
                              ))
                            )}
                          </div>
                        </td>
                        {canSeeApps ? (
                          <td>
                            <Badge tone={accessCount > 0 ? "green" : "muted"}>
                              {accessCount} aplikasi
                            </Badge>
                          </td>
                        ) : null}
                        <td>
                          <div className="iam-actions-cell">
                            <Link
                              href={`/pengguna/${user.id}`}
                              className="iam-btn iam-btn--ghost iam-btn--sm"
                            >
                              Lihat <ArrowRight size={13} />
                            </Link>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="iam-pager">
              <span>
                Menunjukkan {from}–{to} daripada {total}
              </span>
              <div className="iam-pager-actions">
                <button
                  type="button"
                  className="iam-btn iam-btn--ghost iam-btn--sm"
                  onClick={() => setOffset(Math.max(0, offset - LIMIT))}
                  disabled={offset === 0}
                >
                  <ChevronLeft size={14} /> Sebelum
                </button>
                <button
                  type="button"
                  className="iam-btn iam-btn--ghost iam-btn--sm"
                  onClick={() => setOffset(offset + LIMIT)}
                  disabled={to >= total}
                >
                  Seterusnya <ChevronRight size={14} />
                </button>
              </div>
            </div>
          </>
        )}
      </SectionCard>
    </Page>
  );
}
