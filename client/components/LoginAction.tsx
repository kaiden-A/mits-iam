"use client";

import { LoaderCircle, LogIn } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import type { Me } from "@/lib/types";

export function LoginAction({ next }: { next: string }) {
  const router = useRouter();
  const [checking, setChecking] = useState(true);
  const [sessionDenied, setSessionDenied] = useState(false);

  useEffect(() => {
    let cancelled = false;

    // Reuse an existing console session instead of doing another Zitadel
    // round-trip. This is a plain fetch on purpose: apiFetch would redirect
    // a 401 right back to /login and loop.
    void fetch("/api/auth/me", { cache: "no-store" })
      .then(async (res) => {
        if (cancelled) return;
        if (res.ok) {
          const me = (await res.json()) as Me;
          if (me.isAdmin) {
            router.replace(next || "/");
            return;
          }
          setSessionDenied(true);
        }
        setChecking(false);
      })
      .catch(() => {
        if (!cancelled) setChecking(false);
      });

    return () => {
      cancelled = true;
    };
  }, [next, router]);

  if (checking) {
    return (
      <div className="iam-login-form">
        <p className="iam-hint" style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <LoaderCircle size={15} className="iam-spin" />
          Menyemak akaun anda…
        </p>
      </div>
    );
  }

  const loginHref = `/api/auth/login?next=${encodeURIComponent(next)}${
    sessionDenied ? "&prompt=select_account" : ""
  }`;

  return (
    <div className="iam-login-form">
      {sessionDenied ? (
        <p className="iam-alert iam-alert--warning" role="alert">
          Akaun MITS sedia ada tiada akses ke MITS IAM. Pilih akaun lain.
        </p>
      ) : null}
      <a href={loginHref} className="iam-btn iam-btn--primary">
        <LogIn size={15} />
        Teruskan dengan MITS Account
      </a>
    </div>
  );
}
