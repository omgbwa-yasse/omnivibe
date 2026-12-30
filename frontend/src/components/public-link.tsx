"use client";

import { useState } from "react";
import { Check, Copy, ExternalLink } from "lucide-react";

/** The clipboard API only exists on https and localhost: elsewhere, copy through a hidden field. */
async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const field = document.createElement("textarea");
    field.value = text;
    field.style.position = "fixed";
    field.style.opacity = "0";
    document.body.append(field);
    field.select();
    const ok = document.execCommand("copy");
    field.remove();
    return ok;
  }
}

/** Open a public page in a new tab, or copy its full address. */
export function PublicLink({ path, openLabel, en }: { path: string; openLabel: string; en: boolean }) {
  const [state, setState] = useState<"idle" | "done" | "failed">("idle");
  const label = {
    idle: en ? "Copy link" : "Copier le lien",
    done: en ? "Link copied" : "Lien copié",
    failed: en ? "Copy failed" : "Copie impossible",
  }[state];
  return (
    <>
      <a href={path} target="_blank" rel="noreferrer" className="btn-secondary">
        <ExternalLink className="size-4" aria-hidden />
        {openLabel}
      </a>
      <button
        type="button"
        className="btn-secondary"
        onClick={async () => {
          setState((await copy(new URL(path, window.location.origin).href)) ? "done" : "failed");
          setTimeout(() => setState("idle"), 2000);
        }}
      >
        {state === "done" ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
        <span aria-live="polite">{label}</span>
      </button>
    </>
  );
}
