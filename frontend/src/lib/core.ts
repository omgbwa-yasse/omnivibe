import "server-only";

import { request } from "./api";

/** Core modules 1 (organisation chart), 2 (users and rights), 3 (registry), 6 (audit). */

export type Person = { id: number; username: string; name: string };

export type AssignmentRow = {
  id: number;
  user: Person;
  position_id: number;
  kind: "regular" | "interim";
  note: string;
  starts_on: string;
  ends_on: string | null;
  active: boolean;
  delegated_by: Person | null;
};

export type PositionNode = {
  id: number;
  unit_id: number;
  title: string;
  is_active: boolean;
  assignments: AssignmentRow[];
};

export type UnitNode = {
  id: number;
  entity_id: number;
  parent_id: number | null;
  name: string;
  code: string;
  is_active: boolean;
  positions: PositionNode[];
};

export type OrgTree = { entity_id: number; can: string[]; units: UnitNode[] };

export function orgTree(entityId: number, archived = false): Promise<OrgTree> {
  return request<OrgTree>("GET", `/org/tree?entity=${entityId}${archived ? "&archived=true" : ""}`);
}

export type UserRow = {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  name: string;
  email: string;
  is_active: boolean;
  is_superuser: boolean;
  last_login: string | null;
  two_factor: boolean;
};

export type EffectiveRights = {
  is_superuser: boolean;
  positions: { id: number; title: string; unit: string; kind: string; ends_on: string | null }[];
  permissions: {
    permission: string;
    allowed: boolean;
    scopes: { unit_id: number | null; deny: boolean }[];
    origins?: RightOrigin[];
  }[];
};

export function usersList(entityId: number, q = "", offset = 0) {
  const qs = new URLSearchParams({ entity: String(entityId), limit: "50", offset: String(offset) });
  if (q) qs.set("q", q);
  return request<{ data: UserRow[]; total: number; can: string[] }>("GET", `/users?${qs}`);
}

export function userDetail(entityId: number, id: number) {
  return request<UserRow & { rights: EffectiveRights }>("GET", `/users/${id}?entity=${entityId}`);
}

export type PermissionRow = {
  permission: string;
  module: string;
  module_label: string;
  object: string;
  description: string;
};

export async function permissionCatalog(): Promise<PermissionRow[]> {
  return (await request<{ data: PermissionRow[] }>("GET", "/permissions")).data;
}

/** Where an effective right comes from: a profile of an app, a position's own grant, or an individual grant. */
export type RightOrigin = { module: string; profile: string } | { position: string } | { individual: true };

export type GrantRow = {
  id: number;
  permission: string;
  scope: "entity" | "unit";
  deny: boolean;
  /** The profile that created the grant (module 2, F05). */
  profile?: { module: string; profile: string } | null;
  position: { id: number; title: string; unit: string } | null;
  user: { id: number; name: string } | null;
  valid_from: string | null;
  valid_until: string | null;
};

export function grantsList(entityId: number, filter: { position?: string; user?: string } = {}) {
  const qs = new URLSearchParams({ entity: String(entityId) });
  if (filter.position) qs.set("position", filter.position);
  if (filter.user) qs.set("user", filter.user);
  return request<{ data: GrantRow[]; can: string[] }>("GET", `/grants?${qs}`);
}

export type AuditLine = {
  id: number;
  at: string;
  action: string;
  object_type: string;
  object_id: string;
  data: Record<string, unknown>;
  entity_id: number | null;
  actor: { id: number; name: string } | null;
};

export type LoginLine = {
  id: number;
  at: string;
  username: string;
  outcome: string;
  ip: string | null;
  user_agent: string;
};

export function auditLogs(params: URLSearchParams) {
  return request<{ data: AuditLine[]; total: number; limit: number; offset: number; can: string[] }>(
    "GET",
    `/audit/logs?${params}`,
  );
}

export function auditLogins(params: URLSearchParams) {
  return request<{ data: LoginLine[]; total: number; limit: number; offset: number }>("GET", `/audit/logins?${params}`);
}

export type ModuleBrief = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  loaded: boolean;
  enabled: boolean | null;
};

export type ModuleSheet = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  category: string;
  version: string;
  edition: string;
  parent: string | null;
  status: string;
  requires: ModuleBrief[];
  dependents: ModuleBrief[];
  addons: ModuleBrief[];
  incompatible_with: string[];
  permissions: { permission: string; object: string; description: string }[];
  events: { emits: string[]; consumes: string[] };
  settings: { key: string; code: string; type: string; label: string; section: string }[];
  scheduled_tasks: { name: string; schedule?: string }[];
  enabled: boolean | null;
  configured: boolean | null;
  checks: { code: string; ok: boolean; blocking: boolean; label: string; message: string; fix: string }[];
  can_manage: boolean;
};

export function moduleSheet(name: string, entityId?: number) {
  return request<ModuleSheet>(
    "GET",
    `/registry/modules/${encodeURIComponent(name)}${entityId ? `?entity=${entityId}` : ""}`,
  );
}
