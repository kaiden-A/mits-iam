"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

export function CopyButton({ value, label }: { value: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      toast.success("Disalin ke papan klip.");
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      toast.error("Tidak dapat menyalin. Salin secara manual.");
    }
  }

  return (
    <button type="button" className="iam-copy-btn" onClick={() => void copy()}>
      {copied ? <Check size={12} /> : <Copy size={12} />}
      {copied ? "Disalin" : (label ?? "Salin")}
    </button>
  );
}
