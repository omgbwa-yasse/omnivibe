/**
 * Navigation mode (docs/menu-lateral.md): « top » (default) or « side », the module menu moved to a left bar.
 * Kept in a cookie read by the root layout, which sets <html data-nav="side"> before first paint: CSS then hides
 * the module buttons of the top bar and shows the side bar, with no flash and no hydration mismatch.
 */
export const NAV_COOKIE = "omni_nav";
export type NavMode = "top" | "side";

export const navModeOf = (v?: string | null): NavMode => (v === "side" ? "side" : "top");

const EVENT = "omni-nav-mode";

export function currentNavMode(): NavMode {
  if (typeof document === "undefined") return "top";
  return navModeOf(document.documentElement.dataset.nav);
}

export function setNavMode(mode: NavMode) {
  document.documentElement.dataset.nav = mode;
  document.cookie = `${NAV_COOKIE}=${mode}; path=/; max-age=31536000; samesite=lax`;
  window.dispatchEvent(new Event(EVENT));
}

export const toggleNavMode = () => setNavMode(currentNavMode() === "side" ? "top" : "side");

export function onNavMode(fn: () => void) {
  window.addEventListener(EVENT, fn);
  return () => window.removeEventListener(EVENT, fn);
}
