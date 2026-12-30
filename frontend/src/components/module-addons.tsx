import Link from "next/link";

import { ADDON_HOME, ADDON_NAMES } from "@/lib/addon-names";
import { modulesFor } from "@/lib/api";
import { isAssociationAddon } from "@/lib/association-addons";
import { isSiteAddon } from "@/lib/site-addons";
import { currentEntity } from "@/lib/entity";
import { getT } from "@/i18n/server";

/** Links to the add-ons of a module that are enabled for the current entity (screens /apps/<add-on>). */
export async function ModuleAddons({ module }: { module: string }) {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return null;
  const { locale } = await getT();
  const rows = (await modulesFor(entity.id).catch(() => [])).filter(
    // The add-ons of an association or of a site are chosen there, not shown on every page of the module.
    (m) =>
      m.kind === "addon" &&
      m.parent === module &&
      !isAssociationAddon(m.name) &&
      !isSiteAddon(m.name) &&
      m.enabled !== false &&
      ADDON_HOME[m.name] !== null,
  );
  if (!rows.length) return null;
  return (
    <nav className="flex flex-wrap gap-1" aria-label="Add-ons">
      {rows.map((m) => {
        const named = ADDON_NAMES[m.name];
        return (
          <Link key={m.name} href={ADDON_HOME[m.name] ?? `/apps/${m.name}`} className="btn-secondary">
            {named ? (locale === "en" ? named[1] : named[0]) : m.label}
          </Link>
        );
      })}
    </nav>
  );
}

/** Links of the add-ons that work on one record (e.g. the visual editor of a circuit). */
export async function RecordAddons({ module, resource, id }: { module: string; resource: string; id: string }) {
  const { RECORD_ADDONS } = await import("@/lib/addon-names");
  const wanted = RECORD_ADDONS.filter((r) => r.module === module && r.resource === resource);
  if (!wanted.length) return null;
  const entity = await currentEntity().catch(() => null);
  if (!entity) return null;
  const on = new Set(
    (await modulesFor(entity.id).catch(() => [])).filter((m) => m.enabled !== false).map((m) => m.name),
  );
  const shown = wanted.filter((r) => on.has(r.addon));
  if (!shown.length) return null;
  return (
    <>
      {shown.map((r) => (
        <Link key={r.addon} href={r.href(id)} className="btn-secondary">
          {r.label}
        </Link>
      ))}
    </>
  );
}
