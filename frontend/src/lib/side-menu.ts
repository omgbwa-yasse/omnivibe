import { type MenuItem } from "@/lib/module-menus";

/** Classification of a module menu (docs/menu-lateral.md): shared by the side menu, its phone drawer and
 *  the bottom tab bar (« New » button). */
const MAX_PINNED = 5;
const MAX_GROUPS = 4;

export const path = (h: string) => h.split("?")[0];
const isStats = (m: MenuItem) => m.slug === "statistics" || path(m.href) === "/statistics";
const isConfig = (m: MenuItem) =>
  m.slug === "settings" ||
  /^(configuration|paramètres|settings|réglages)$/i.test(m.fr) ||
  /\/(config|settings)$/.test(path(m.href));
const isCreate = (m: MenuItem) =>
  !m.children && (/\/new$/.test(path(m.href)) || /^(nouve(au|lle|l)|enregistrer|new )/i.test(m.fr));

export type SideMenu = {
  pinned: MenuItem[];
  create?: MenuItem;
  groups: { label: MenuItem; items: MenuItem[] }[];
  stats?: MenuItem;
  config?: MenuItem;
};

/** Default classification of a module menu (section 3 of the spec). */
export function sideMenuOf(items: MenuItem[]): SideMenu {
  const stats = items.find(isStats);
  const config = items.find((m) => m !== stats && isConfig(m));
  const rest = items.filter((m) => m !== stats && m !== config);
  const create = rest.find((m) => m.create) ?? rest.find(isCreate);
  const flat = rest.filter((m) => !m.children && m !== create);
  const sections = rest.filter((m) => m.children);
  let room = MAX_PINNED - (create ? 1 : 0);
  if (flat.length === room + 1) room += 1; // a section « Autres » holding one button would only hide it
  const pinned = flat.slice(0, room);
  const groups = sections.map((s) => ({ label: s, items: s.children! }));
  const extra = flat.slice(room);
  if (extra.length) groups.push({ label: { href: extra[0].href, fr: "Autres", en: "More" }, items: extra });
  if (groups.length > MAX_GROUPS) {
    const tail = groups.splice(MAX_GROUPS - 1);
    groups.push({ label: { href: tail[0].label.href, fr: "Autres", en: "More" }, items: tail.flatMap((g) => g.items) });
  }
  return { pinned, create, groups, stats, config };
}
