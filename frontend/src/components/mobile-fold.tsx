"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";

/** Phones (and tablets with `below="lg"`): a bulky block (filters, a tree) folds behind one button that says
 *  what it holds and what is chosen; from the breakpoint up it shows as before, without the button. */
export function MobileFold({
  label,
  summary,
  icon,
  below = "md",
  children,
}: {
  label: string;
  /** What is chosen now (« 2 actifs », the open heading…), shown on the button. */
  summary?: string;
  icon?: React.ReactNode;
  below?: "md" | "lg";
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const hideBtn = below === "lg" ? "lg:hidden" : "md:hidden";
  const hideBody = below === "lg" ? "max-lg:hidden" : "max-md:hidden";
  return (
    <div>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className={`card flex min-h-11 w-full items-center gap-2 px-3 text-start text-sm ${hideBtn}`}
      >
        {icon}
        <span className="font-medium">{label}</span>
        {summary && <span className="min-w-0 flex-1 truncate text-muted">· {summary}</span>}
        <ChevronDown
          className={`ms-auto size-4 shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
          aria-hidden
        />
      </button>
      <div className={open ? (below === "lg" ? "max-lg:mt-2" : "max-md:mt-2") : hideBody}>{children}</div>
    </div>
  );
}
