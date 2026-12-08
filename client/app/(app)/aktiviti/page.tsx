"use client";

import { ChevronLeft, ChevronRight, ScrollText } from "lucide-react";
import { useState } from "react";

import { Badge, EmptyState, Skeleton } from "@/components/ui/bits";
import { Page, PageHeader, SectionCard } from "@/components/ui/page";
import { actionLabel, formatDateTime } from "@/lib/format";
import { useAudit } from "@/lib/queries";

const LIMIT = 40;

export default function ActivityPage() {
  const [offset, setOffset] = useState(0);
  const audit = useAudit(offset, LIMIT);
  const total = audit.data?.total ?? 0;
  const from = total === 0 ? 0 : offset + 1;
  const to = Math.min(offset + LIMIT, total);

  return (
    <Page>
      <PageHeader
        eyebrow="Jejak audit"
        title="Aktiviti"
        description="Perubahan terkini dalam MITS IAM."
      />

      <SectionCard flush>
        {audit.isLoading ? (
          <div style={{ padding: 20 }} className="iam-stack">
            <Skeleton style={{ height: 42 }} />
            <Skeleton style={{ height: 42 }} />
            <Skeleton style={{ height: 42 }} />
          </div>
        ) : audit.isError ? (
          <div style={{ padding: 20 }}>
            <div className="iam-alert iam-alert--danger">
              {audit.error instanceof Error ? audit.error.message : "Gagal memuatkan aktiviti."}
            </div>
          </div>
        ) : (audit.data?.events.length ?? 0) === 0 ? (
          <EmptyState
            icon={<ScrollText size={18} />}
            title="Belum ada aktiviti"
            body="Perubahan pengguna, jawatan dan aplikasi akan muncul di sini."
          />
        ) : (
          <>
            <div className="iam-table-wrap">
              <table className="iam-table">
                <thead>
                  <tr>
                    <th>Masa</th>
                    <th>Pelaku</th>
                    <th>Tindakan</th>
                    <th>Sasaran</th>
                  </tr>
                </thead>
                <tbody>
                  {audit.data?.events.map((event) => (
                    <tr key={event.id}>
                      <td className="iam-small iam-muted" style={{ whiteSpace: "nowrap" }}>
                        {formatDateTime(event.createdAt)}
                      </td>
                      <td>
                        <div className="iam-cell-main">
                          <div>
                            <strong>{event.actorName || "Sistem"}</strong>
                            <span>{event.actorEmail || "—"}</span>
                          </div>
                        </div>
                      </td>
                      <td>
                        <Badge tone="green">{actionLabel(event.action)}</Badge>
                      </td>
                      <td>
                        <div className="iam-cell-main">
                          <div>
                            <strong>{event.targetName || "—"}</strong>
                            <span className="iam-mono">{event.targetType}</span>
                          </div>
                        </div>
                      </td>
                    </tr>
                  ))}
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
