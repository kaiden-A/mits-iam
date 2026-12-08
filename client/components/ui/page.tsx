import Link from "next/link";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

export function Page({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("iam-page", className)}>{children}</div>;
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="iam-page-head">
      <div>
        {eyebrow ? <p className="iam-eyebrow">{eyebrow}</p> : null}
        <h1 className="iam-page-title">{title}</h1>
        {description ? <p className="iam-page-sub">{description}</p> : null}
      </div>
      {actions ? <div className="iam-page-actions">{actions}</div> : null}
    </header>
  );
}

export function SectionCard({
  title,
  description,
  actions,
  children,
  className,
  flush = false,
}: {
  title?: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  flush?: boolean;
}) {
  return (
    <section className={cn("iam-card", className)}>
      {title || actions ? (
        <header className="iam-card-head">
          <div>
            {title ? <h2 className="iam-card-title">{title}</h2> : null}
            {description ? <p className="iam-card-sub">{description}</p> : null}
          </div>
          {actions ? <div className="iam-card-actions">{actions}</div> : null}
        </header>
      ) : null}
      <div className={cn("iam-card-body", flush && "iam-card-body--flush")}>{children}</div>
    </section>
  );
}

export function BackLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="iam-link iam-small">
      ← {children}
    </Link>
  );
}
