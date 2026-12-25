"use client";

import { useEffect, useId, useState } from "react";

/** Tabs of a record sheet ( 's notebook): the main fields first, the rest one click away. */
export function FieldTabs({ tabs }: { tabs: { label: string; content: React.ReactNode; id?: string }[] }) {
  const [on, setOn] = useState(0);
  const base = useId();
  // A smart button links to #<tab id>: open that tab.
  useEffect(() => {
    const pick = () => {
      const i = tabs.findIndex((t) => t.id && `#${t.id}` === window.location.hash);
      if (i >= 0) setOn(i);
    };
    pick();
    window.addEventListener("hashchange", pick);
    return () => window.removeEventListener("hashchange", pick);
  }, [tabs]);
  return (
    <div>
      <div role="tablist" className="mb-3 flex gap-1 border-b border-line">
        {tabs.map((t, i) => (
          <button
            key={t.label}
            id={`${base}-t${i}`}
            role="tab"
            type="button"
            aria-selected={on === i}
            aria-controls={t.id ?? `${base}-p${i}`}
            tabIndex={on === i ? 0 : -1}
            onClick={() => setOn(i)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
                const n = (on + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length;
                setOn(n);
                document.getElementById(`${base}-t${n}`)?.focus();
              }
            }}
            className={`-mb-px border-b-2 px-3 py-1.5 text-sm ${on === i ? "border-brand font-medium text-brand" : "border-transparent text-muted hover:text-fg"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tabs.map((t, i) => (
        <div
          key={t.label}
          id={t.id ?? `${base}-p${i}`}
          role="tabpanel"
          aria-labelledby={`${base}-t${i}`}
          hidden={on !== i}
        >
          {t.content}
        </div>
      ))}
    </div>
  );
}
