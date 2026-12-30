import "server-only";

import { list, type FieldMeta, type ModuleSchema, type ResourceMeta } from "./apps";
import { request } from "./api";

export type ManagedResource = Omit<ResourceMeta, "fields"> & {
  area: string;
  /** `create_only`: asked on creation, never shown afterwards (the person behind a new member). */
  fields: (FieldMeta & { create_only?: boolean })[];
};
export type ManageSchema = Omit<ModuleSchema, "resources"> & {
  entity_id: number;
  association: { id: number; name: string };
  areas: string[];
  can_delegate: boolean;
  resources: ManagedResource[];
};
export type Delegation = {
  id: number;
  member: string;
  grantor: string;
  area: string;
  valid_until: string | null;
  effective: boolean;
  can_revoke: boolean;
};
export type Delegations = {
  areas: string[];
  members: { value: string; label: string }[];
  data: Delegation[];
};

export const AREA_LABELS: Record<string, [fr: string, en: string]> = {
  members: ["Adhérents", "Members"],
  finances: ["Finances", "Finances"],
  governance: ["Réunions et élections", "Meetings and elections"],
  life: ["Vie associative", "Association life"],
  solidarity: ["Solidarité", "Solidarity"],
  documents: ["Documents", "Documents"],
};
export const areaLabel = (area: string, en: boolean) => AREA_LABELS[area]?.[en ? 1 : 0] ?? area;

/** Portal slugs end with the id of the association (associationPortalSlug); null when there is none. */
export function associationIdOf(slug: string): number | null {
  const id = /-(\d+)$/.exec(slug)?.[1];
  return id ? Number(id) : null;
}

export const manageSchema = (id: number) => request<ManageSchema>("GET", `/associations_portal/manage/${id}/_schema`);

export const delegations = (id: number) => request<Delegations>("GET", `/associations_portal/manage/${id}/delegations`);

/** Records opened from the tabs: the lines of another record stay inside it. */
export const listedIn = (s: ManageSchema, area: string) => s.resources.filter((r) => r.area === area && !r.part_of);

/** Choices of the operation parameters that are the id of a record (moving a member to another section). */
export async function parameterOptions(
  s: ManageSchema,
  names: string[],
): Promise<Record<string, { value: string; label: string }[]>> {
  if (!names.includes("section_id")) return {};
  const page = await list(`associations_portal/manage/${s.association.id}/sections`, { limit: 200, ordering: "name" });
  return { section_id: page.data.map((r) => ({ value: String(r.id), label: r._label ?? `#${r.id}` })) };
}
