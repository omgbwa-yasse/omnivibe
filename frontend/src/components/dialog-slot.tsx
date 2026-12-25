"use client";

import { useEffect, useRef, useState } from "react";
import { Plus } from "lucide-react";

import { FormDialog } from "@/components/form-dialog";

/**
 * Puts a creation form behind a button (Hick /  : the list first, the form on demand).
 * The dialog closes by itself once the form inside reports success (`role="status"`).
 */
export function DialogSlot({
  label,
  hint,
  icon = true,
  tone = "primary",
  children,
}: {
  label: string;
  hint?: string;
  /** Show the "+" of a creation (off for an operation such as "Validate…"). */
  icon?: boolean;
  tone?: "primary" | "secondary";
  children: React.ReactNode;
}) {
  const box = useRef<HTMLDivElement>(null);
  const [done, setDone] = useState(0);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const seen = new WeakSet<Element>();
    const obs = new MutationObserver(() => {
      const ok = el.querySelector('[role="status"]');
      if (ok && !seen.has(ok)) {
        seen.add(ok);
        setDone((n) => n + 1);
      }
    });
    obs.observe(el, { childList: true, subtree: true });
    return () => obs.disconnect();
  }, []);
  return (
    <FormDialog
      label={
        <span className="inline-flex items-center gap-1.5">
          {icon && <Plus className="size-4" aria-hidden />}
          {label}
        </span>
      }
      done={done}
      tone={tone}
    >
      <div ref={box}>
        {hint && <p className="mb-3 text-sm text-muted">{hint}</p>}
        {children}
      </div>
    </FormDialog>
  );
}
