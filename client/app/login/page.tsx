import type { Metadata } from "next";
import { Check, Lock } from "lucide-react";

import { LogoMark, SchoolCrest } from "@/components/Brand";
import { LoginAction } from "@/components/LoginAction";

export const metadata: Metadata = {
  title: "Log masuk",
};

const LOCAL_ORIGIN = "https://iam.invalid";

function safeNext(value: string | undefined): string {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) {
    return "/";
  }
  try {
    const url = new URL(value, LOCAL_ORIGIN);
    if (url.origin !== LOCAL_ORIGIN) return "/";
    if (url.pathname === "/login" || url.pathname.startsWith("/login/")) return "/";
    return `${url.pathname}${url.search}${url.hash}`;
  } catch {
    return "/";
  }
}

const POINTS = [
  "Kata laluan dikendalikan oleh MITS Account.",
  "Jawatan menentukan aplikasi yang boleh digunakan.",
  "Setiap perubahan direkodkan.",
];

const ERROR_MESSAGES: Record<string, string> = {
  access_denied: "Log masuk dibatalkan.",
  invalid_state: "Log masuk gagal. Cuba lagi.",
  token_exchange_failed: "Log masuk tidak dapat dilengkapkan. Cuba lagi.",
  invalid_token: "Pengesahan log masuk gagal. Cuba lagi.",
  forbidden: "Akaun anda tiada akses ke MITS IAM. Hubungi pentadbir.",
  forbidden_org: "Akaun ini bukan akaun MITS.",
  idp_unavailable: "Log masuk tidak tersedia buat sementara. Cuba lagi.",
  inactive: "Akaun ini tidak aktif.",
};

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string; error?: string }>;
}) {
  const params = await searchParams;
  const next = safeNext(typeof params.next === "string" ? params.next : undefined);
  const errorCode = typeof params.error === "string" ? params.error : null;
  const error = errorCode
    ? (ERROR_MESSAGES[errorCode] ?? "Log masuk gagal. Sila cuba lagi.")
    : null;

  return (
    <main className="iam-login">
      <aside className="iam-login-aside">
        <div className="iam-login-brand">
          <LogoMark size={44} />
          <span className="iam-brand-text">
            <strong style={{ color: "#fff" }}>MITS IAM</strong>
            <span>Konsol Identiti</span>
          </span>
        </div>

        <div className="iam-login-copy">
          <p className="iam-eyebrow" style={{ color: "var(--gold-soft)" }}>
            Log masuk
          </p>
          <h2>Satu akaun untuk semua sistem MITS.</h2>
          <p>
            Gunakan akaun MITS anda untuk mengurus pengguna, jawatan dan akses aplikasi.
          </p>
          <ul className="iam-login-points">
            {POINTS.map((point) => (
              <li key={point}>
                <Check size={15} />
                {point}
              </li>
            ))}
          </ul>
        </div>

        <p className="iam-login-foot">
          <Lock size={13} />
          Log masuk selamat melalui MITS Account.
        </p>
      </aside>

      <section className="iam-login-main">
        <div className="iam-login-card">
          <div className="iam-login-school">
            <SchoolCrest height={52} />
            <span className="iam-login-school-text">
              <strong>Sekolah MITS</strong>
              <span>Profesionalis Quranik</span>
            </span>
          </div>
          <h1>Log masuk ke MITS IAM</h1>
          <p>Gunakan akaun MITS anda untuk meneruskan.</p>

          {error ? (
            <p className="iam-alert iam-alert--danger" style={{ marginTop: 16 }} role="alert">
              {error}
            </p>
          ) : null}

          <LoginAction next={next} />

          <p className="iam-login-note">
            Kata laluan dan bantuan akaun dikendalikan oleh MITS Account. Jika akaun anda
            belum aktif, hubungi pentadbir.
          </p>
        </div>
      </section>
    </main>
  );
}
