"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";

export function CopyLink({ url, label = "Lien de paiement" }: { url: string; label?: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="flex gap-2">
      <input
        readOnly
        value={url}
        className="input flex-1 font-mono text-xs"
        aria-label={label}
        onFocus={(e) => e.currentTarget.select()}
      />
      <button
        type="button"
        className="btn-secondary"
        onClick={async () => {
          await navigator.clipboard.writeText(url);
          setDone(true);
          setTimeout(() => setDone(false), 2000);
        }}
      >
        {done ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
        {done ? "Copié" : "Copier"}
      </button>
    </div>
  );
}
