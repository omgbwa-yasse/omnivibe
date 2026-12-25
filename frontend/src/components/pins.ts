"use client";

import { useSyncExternalStore } from "react";

/** Applications pinned on the top bar (at most MAX_PINS), kept per browser. */
export const MAX_PINS = 10;
const KEY = "omni.pinned-apps";
const EVENT = "omni:pins";
export const DEFAULT_PINS = ["/mail", "/tasks", "/calendar", "/contacts", "/dashboards"];

let cache: { raw: string | null; value: string[] } = { raw: null, value: DEFAULT_PINS };

function read(): string[] {
  const raw = window.localStorage.getItem(KEY);
  if (raw !== cache.raw) {
    let value = DEFAULT_PINS;
    try {
      const parsed = raw ? JSON.parse(raw) : null;
      if (Array.isArray(parsed)) value = parsed.filter((x) => typeof x === "string").slice(0, MAX_PINS);
    } catch {
      value = DEFAULT_PINS;
    }
    cache = { raw, value };
  }
  return cache.value;
}

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function usePins(): string[] {
  return useSyncExternalStore(subscribe, read, () => DEFAULT_PINS);
}

/** Pin or unpin; returns false when the bar is already full. */
export function togglePin(href: string): boolean {
  const current = read();
  const next = current.includes(href) ? current.filter((h) => h !== href) : [...current, href];
  if (next.length > MAX_PINS) return false;
  window.localStorage.setItem(KEY, JSON.stringify(next));
  window.dispatchEvent(new Event(EVENT));
  return true;
}
