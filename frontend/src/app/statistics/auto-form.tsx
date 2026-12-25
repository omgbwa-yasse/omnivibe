"use client";

/** GET form that applies itself when a list is changed (module, kind of record, grouping…). */
export function AutoForm({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <form
      method="get"
      className={className}
      onChange={(e) => {
        const t = e.target as HTMLElement;
        if (t.tagName !== "SELECT") return;
        const form = e.currentTarget;
        // A new module or kind of record: its filters no longer apply.
        if (t.getAttribute("name") === "module" || t.getAttribute("name") === "res") {
          for (const el of Array.from(form.elements) as HTMLInputElement[]) {
            if (el.dataset.filter !== undefined) el.disabled = true;
          }
          if (t.getAttribute("name") === "module")
            (form.elements.namedItem("res") as HTMLSelectElement | null)?.setAttribute("disabled", "");
        }
        form.requestSubmit();
      }}
    >
      {children}
    </form>
  );
}
