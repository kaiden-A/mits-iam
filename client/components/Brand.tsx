import Image from "next/image";

import { cn } from "@/lib/utils";

export function LogoMark({
  size = 38,
  className,
}: {
  size?: number;
  className?: string;
}) {
  return (
    <span
      className={cn("iam-brand-mark", className)}
      style={{ width: size, height: size }}
    >
      <Image src="/logo.png" alt="" width={size} height={size} priority />
    </span>
  );
}

const CREST_RATIO = 244 / 307;
const CREST_FRAME = 4;

export function SchoolCrest({
  height = 44,
  className,
}: {
  height?: number;
  className?: string;
}) {
  const width = Math.round(height * CREST_RATIO);
  return (
    <span
      className={cn("iam-school-crest", className)}
      style={{ width: width + CREST_FRAME * 2, height: height + CREST_FRAME * 2 }}
      role="img"
      aria-label="Logo Sekolah MITS"
    >
      <Image
        src="/logo-mitsai.jpg"
        alt=""
        width={width}
        height={height}
        sizes={`${width}px`}
        priority
      />
    </span>
  );
}
