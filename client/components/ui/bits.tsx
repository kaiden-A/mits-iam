"use client";

import { LoaderCircle } from "lucide-react";
import type { CSSProperties, ReactNode } from "react";

import { initials, roleTone, stateLabel, stateTone, titleCase } from "@/lib/format";
import { cn } from "@/lib/utils";

const AVATAR_COLORS = ["#0f766e", "#366b88", "#8a611d", "#7a4f6d", "#a94732", "#3f6e5e"];

function avatarColor(name: string): string {
  const total = [...name].reduce((sum, char) => sum + char.charCodeAt(0), 0);
  return AVATAR_COLORS[total % AVATAR_COLORS.length];
}

export function Avatar({
  name,
  size = 32,
  className,
}: {
  name: string;
  size?: number;
  className?: string;
}) {
  return (
    <span
      className={cn("iam-avatar", className)}
      style={
        {
          width: size,
          height: size,
          background: avatarColor(name),
          fontSize: Math.max(9, Math.round(size * 0.36)),
        } as CSSProperties
      }
      aria-hidden="true"
    >
      {initials(name)}
    </span>
  );
}

export type BadgeTone = "green" | "gold" | "blue" | "muted" | "danger";

export function Badge({
  children,
  tone = "muted",
  className,
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return <span className={cn("iam-badge", `iam-badge--${tone}`, className)}>{children}</span>;
}

export function RoleChip({ role, label }: { role: string; label?: string }) {
  return (
    <span className={cn("iam-chip", role === "super_admin" && "iam-chip--gold")}>
      {label ?? titleCase(role)}
    </span>
  );
}

export function RoleBadge({ role, label }: { role: string; label?: string }) {
  return <Badge tone={roleTone(role)}>{label ?? titleCase(role)}</Badge>;
}

export function StateBadge({ state }: { state: string }) {
  return <Badge tone={stateTone(state)}>{stateLabel(state)}</Badge>;
}

export function EmptyState({
  icon,
  title,
  body,
  action,
}: {
  icon: ReactNode;
  title: string;
  body?: string;
  action?: ReactNode;
}) {
  return (
    <div className="iam-empty">
      <span className="iam-empty-icon">{icon}</span>
      <h3>{title}</h3>
      {body ? <p>{body}</p> : null}
      {action ? <div className="iam-row">{action}</div> : null}
    </div>
  );
}

export function Skeleton({
  className,
  style,
}: {
  className?: string;
  style?: CSSProperties;
}) {
  return <span className={cn("iam-skeleton", className)} style={style} aria-hidden="true" />;
}

export function Spinner({ label = "Memuatkan" }: { label?: string }) {
  return (
    <span role="status" aria-label={label} className="iam-row">
      <LoaderCircle size={17} className="iam-spin" />
    </span>
  );
}
