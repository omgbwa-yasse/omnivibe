import "server-only";

import { cache } from "react";
import { notFound, redirect } from "next/navigation";

import { request } from "./api";
import type { FieldMeta, ModuleSchema } from "./apps";
import { addonModule, addonText, type AssociationAddon } from "./association-addons";
import { associationPortalSlug } from "./association-portal-slug";
import { ApiForbiddenError, ApiNotFoundError } from "./outlet";

export type AssociationAdmin = {
  association: { id: number; name: string; entity_id: number };
  can_manage: boolean;
  addons: AssociationAddon[];
};

/** An add-on opened inside one association: what the generic screens need to stay inside it. */
export type AssociationScope = {
  associationId: number;
  entityId: number;
  addon: { fr: string; en: string };
  home: string;
  base: string;
  crumbs: { label: string; href: string }[];
};

const load = cache((id: number) => request<AssociationAdmin>("GET", `/associations/associations/${id}/addons`));

/** Association of an address and its add-ons; null when the user does not work in the entity (plain member).
 *  The address follows the name: an old or shortened one is redirected (`rest`: what follows the slug). */
export async function associationAdmin(slug: string, rest = ""): Promise<AssociationAdmin | null> {
  const id = Number(/-(\d+)$/.exec(slug)?.[1]);
  if (!id) notFound();
  let data: AssociationAdmin;
  try {
    data = await load(id);
  } catch (error) {
    if (error instanceof ApiForbiddenError || error instanceof ApiNotFoundError) return null;
    throw error;
  }
  const canonical = associationPortalSlug(data.association.name, id);
  if (canonical !== slug) redirect(`/association/${canonical}${rest}`);
  return data;
}

/** Scope of an add-on address; the add-on must be on for this association. */
export async function associationScope(slug: string, feature: string, rest = ""): Promise<AssociationScope> {
  const admin = await associationAdmin(slug, `/${feature}${rest}`);
  const home = `/association/${slug}`;
  if (!admin) redirect(home);
  const name = addonModule(feature);
  const addon = admin.addons.find((a) => a.name === name);
  if (!addon) notFound();
  if (!addon.enabled) redirect(admin.can_manage ? `${home}/addons` : home);
  return {
    associationId: admin.association.id,
    entityId: admin.association.entity_id,
    addon: { fr: addonText(addon, false).name, en: addonText(addon, true).name },
    home,
    base: `${home}/${feature}`,
    crumbs: [
      { label: "Associations", href: "/apps/associations" },
      { label: admin.association.name, href: admin.can_manage ? `${home}/addons` : home },
    ],
  };
}

/** Same schema, whose links only offer the records of the association (its members, its sections…). */
export function inAssociation(s: ModuleSchema, associationId: number): ModuleSchema {
  const narrowed = (f: FieldMeta): FieldMeta => {
    if (!f.related) return f;
    const { endpoint, module } = f.related;
    const own = s.resources.find((r) => r.endpoint === endpoint);
    const key = own ? own.association_filter : module === "associations" && f.name !== "association_id" ? "association_id" : null;
    return key ? { ...f, related: { ...f.related, extra: { [key]: String(associationId) } } } : f;
  };
  return { ...s, resources: s.resources.map((r) => ({ ...r, fields: r.fields.map(narrowed) })) };
}
