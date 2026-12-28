"use client";

import { useEffect } from "react";

/** Prepares every data table of the page for the phone layout (globals.css, « one block per row »): a table
 *  with column headings gets data-cards, and each cell the heading of its column in data-label. Tables
 *  without headings (layout) and tables marked data-keep are left alone. Runs again when the page changes. */
function prepare(root: ParentNode) {
  for (const table of root.querySelectorAll<HTMLTableElement>("table:not([data-keep])")) {
    const heads = table.tHead?.rows[0]?.cells;
    if (!heads || !heads.length) continue;
    const labels: string[] = [];
    for (const th of Array.from(heads)) {
      const text = (th.textContent ?? "").trim();
      for (let i = 0; i < (th.colSpan || 1); i++) labels.push(text);
    }
    for (const body of Array.from(table.tBodies)) {
      for (const row of Array.from(body.rows)) {
        let col = 0;
        for (const cell of Array.from(row.cells)) {
          const label = labels[col] ?? "";
          if (cell.getAttribute("data-label") !== label) cell.setAttribute("data-label", label);
          col += cell.colSpan || 1;
        }
      }
    }
    if (!table.hasAttribute("data-cards")) table.setAttribute("data-cards", "");
  }
}

/** Waits until the streamed page is hydrated: touching a server-rendered table before React has hydrated it
 *  makes React report a hydration mismatch (« attributes didn't match »). Load event, then an idle moment. */
function afterHydration(run: () => void): () => void {
  let cancelled = false;
  let idle = 0;
  const go = () => {
    if (cancelled) return;
    if ("requestIdleCallback" in window) idle = window.requestIdleCallback(run, { timeout: 1500 });
    else idle = setTimeout(run, 300) as unknown as number;
  };
  if (document.readyState === "complete") go();
  else window.addEventListener("load", go, { once: true });
  return () => {
    cancelled = true;
    window.removeEventListener("load", go);
    if ("cancelIdleCallback" in window) window.cancelIdleCallback(idle);
    else clearTimeout(idle);
  };
}

export function ResponsiveTables() {
  useEffect(() => {
    const main = document.getElementById("main");
    if (!main) return;
    let observer: MutationObserver | null = null;
    const cancel = afterHydration(() => {
      prepare(main);
      let queued = false;
      observer = new MutationObserver(() => {
        if (queued) return;
        queued = true;
        requestAnimationFrame(() => {
          queued = false;
          prepare(main);
        });
      });
      observer.observe(main, { childList: true, subtree: true });
    });
    return () => {
      cancel();
      observer?.disconnect();
    };
  }, []);
  return null;
}
