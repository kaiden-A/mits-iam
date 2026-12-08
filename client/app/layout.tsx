import type { Metadata, Viewport } from "next";
import { IBM_Plex_Mono, Manrope, Sora } from "next/font/google";

import { Providers } from "@/components/Providers";

import "./globals.css";

const sora = Sora({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-sora",
  display: "swap",
});

const manrope = Manrope({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-manrope",
  display: "swap",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-plex-mono",
  display: "swap",
});

const ICON =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='9' fill='%2312231b'/%3E%3Cpath d='M8 23V9h3.2l4.8 8.2L20.8 9H24v14h-3v-8.4l-4 6.8h-2l-4-6.8V23H8Z' fill='%23c79a45'/%3E%3C/svg%3E";

export const metadata: Metadata = {
  title: {
    default: "MITS IAM",
    template: "%s · MITS IAM",
  },
  description: "Konsol identiti MITS: urus pengguna, jawatan dan akses aplikasi.",
  applicationName: "MITS IAM",
  robots: { index: false, follow: false },
  icons: {
    icon: [{ url: ICON, type: "image/svg+xml" }],
  },
};

export const viewport: Viewport = {
  colorScheme: "light",
  themeColor: "#12231b",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="ms"
      className={`${sora.variable} ${manrope.variable} ${plexMono.variable}`}
    >
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
