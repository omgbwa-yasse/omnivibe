"use client";

/** Phones: the module menu opens as a drawer from the bottom bar's « Menu » button (docs/menu-lateral.md). */
let open = false;
const listeners = new Set<() => void>();

export const drawerStore = {
  get: () => open,
  set(value: boolean) {
    if (value === open) return;
    open = value;
    listeners.forEach((fn) => fn());
  },
  subscribe(fn: () => void) {
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  },
};
