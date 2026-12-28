"use server";

import { schema, type ModuleSchema } from "@/lib/apps";
import { MAX_MENU, type MenuItem } from "@/lib/module-menus";
import { MODULE_SCREENS } from "@/lib/module-screens";

/** Groups holding the reference data of a module: they go to « Configuration », last ( ). */
const CONFIG = /^(référentiels?|paramétrage|configuration|administration|réglages)$/i;

/** Kinds of records of the module menu: sub-records (lines of a parent) stay inside their parent. */
export async function menuResources(s: ModuleSchema) {
  const top = s.resources.filter((r) => !r.part_of);
  return {
    main: top.filter((r) => !CONFIG.test(r.group ?? "")),
    config: top.filter((r) => CONFIG.test(r.group ?? "")),
  };
}

/** Top bar of a business module (/apps/<module>), as in  : one dropdown per section of daily work,
 *  the module's own screens, then « Configuration » and « Statistiques ». */
export async function appMenu(module: string): Promise<MenuItem[]> {
  if (!/^[a-z_]+$/.test(module)) return [];
  try {
    const s = await schema(module);
    const { main, config } = await menuResources(s);
    const entry = (r: (typeof main)[number]): MenuItem => ({
      href: `/apps/${module}/${r.slug}`,
      fr: r.label_plural,
      en: r.label_plural,
      slug: r.slug,
      icon: r.icon,
      short: r.short,
      count: r.count ? `/${r.endpoint}?${r.count}` : undefined,
    });
    const out: MenuItem[] = [];
    // Declared pinned entries first (VResource.pin), then the « New … » button (VResource.create).
    const pinned = main.filter((r) => r.pin).sort((a, b) => (a.pin ?? 0) - (b.pin ?? 0));
    for (const r of pinned) out.push(entry(r));
    const maker = main.find((r) => r.create);
    if (maker)
      out.push({
        href: `/apps/${module}/${maker.slug}?new=1`,
        // Same wording as the list's own « + <label> » button (the side menu adds the + icon).
        fr: maker.label,
        en: maker.label,
        slug: "new",
        create: true,
      });
    const sections = new Map<string, MenuItem[]>();
    for (const r of main) {
      if (r.pin) continue;
      if (!r.group) out.push(entry(r));
      else sections.set(r.group, [...(sections.get(r.group) ?? []), entry(r)]);
    }
    for (const [group, items] of sections)
      out.push(items.length === 1 ? items[0] : { ...items[0], fr: group, en: group, short: group, children: items });
    for (const m of MODULE_SCREENS[module] ?? []) out.push({ href: m.href, fr: m.fr, en: m.en });
    if (config.length)
      out.push({
        href: `/apps/${module}/${config[0].slug}`,
        fr: "Configuration",
        en: "Configuration",
        slug: "settings",
        icon: "settings",
        children: config.map(entry),
      });
    out.push({ href: `/statistics?module=${module}`, fr: "Statistiques", en: "Statistics", slug: "statistics" });
    return out.slice(0, MAX_MENU + 4);
  } catch {
    return [];
  }
}
