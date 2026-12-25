import "server-only";

import { request } from "./api";

/** Module 134 Helpdesk — rows of modules/helpdesk/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type TicketStatus = "new" | "assigned" | "in_progress" | "waiting" | "resolved" | "closed" | "cancelled";
export type TicketAction =
  "assign" | "start" | "wait" | "resume" | "resolve" | "close" | "reopen" | "cancel" | "comment" | "comment_internal";

export type TicketRow = {
  id: string;
  entity_id: number;
  number: string;
  kind: "incident" | "request";
  title: string;
  status: TicketStatus;
  priority: "low" | "medium" | "high" | "critical";
  category_label: string | null;
  requester_name: string | null;
  assignee_id: number | null;
  assignee_name: string | null;
  team_name: string | null;
  asset_label: string | null;
  resolution_due: string | null;
  breached: boolean;
  created_at: string;
  allowed_actions: TicketAction[];
};

export type TicketDetail = TicketRow & {
  description: string;
  resolution: string;
  satisfaction: number | null;
  cancel_reason: string;
  reopen_count: number;
  comments: { id: string; author: string | null; body: string; internal: boolean; created_at: string }[];
};

export type AssetRow = {
  id: string;
  tag: string;
  name: string;
  type_label: string;
  status: "in_stock" | "assigned" | "in_repair" | "retired";
  serial_number: string;
  hostname: string;
  holder_id: number | null;
  holder_name: string | null;
  warranty_until: string | null;
  location: string;
};

export type LicenseRow = {
  id: string;
  software_name: string;
  publisher: string;
  kind: "per_user" | "per_device" | "site";
  seats: number;
  used: number;
  expires_on: string | null;
  expired: boolean;
  license_key: string | null;
  seats_detail: { id: string; user: string | null; asset: string | null; assigned_on: string }[];
};

export type HelpdeskRefs = {
  categories: { id: number; code: string; label: string; is_active: boolean; team_id: number | null }[];
  asset_types: { id: number; code: string; label: string; prefix: string; is_active: boolean }[];
  sla_rules: {
    id: string;
    category_id: number | null;
    priority: "low" | "medium" | "high" | "critical";
    response_hours: number;
    resolution_hours: number;
  }[];
};
export type TicketBacklog = { open: number; breached: number; unassigned: number; by_priority: Record<string, number> };

const qs = (p: Record<string, string | number | undefined>) =>
  new URLSearchParams(
    Object.entries(p).filter(([, v]) => v !== undefined && v !== "") as [string, string][],
  ).toString();

export const tickets = (p: Record<string, string | number | undefined>) =>
  request<List<TicketRow>>("GET", `/helpdesk/tickets?${qs(p)}`);
export const ticket = (id: string) => request<TicketDetail>("GET", `/helpdesk/tickets/${encodeURIComponent(id)}`);
export const assets = (p: Record<string, string | number | undefined>) =>
  request<List<AssetRow>>("GET", `/helpdesk/assets?${qs(p)}`);
export const licenses = (entity: number) =>
  request<List<LicenseRow>>("GET", `/helpdesk/licenses?entity=${entity}&limit=200`);
export const helpdeskRefs = (entity: number) => request<HelpdeskRefs>("GET", `/helpdesk/references?entity=${entity}`);
export const ticketBacklog = (entity: number) =>
  request<TicketBacklog>("GET", `/helpdesk/reports/backlog?entity=${entity}`);

export const TICKET_TONE: Record<TicketStatus, "neutral" | "brand" | "info" | "warning" | "success"> = {
  new: "info",
  assigned: "info",
  in_progress: "brand",
  waiting: "warning",
  resolved: "success",
  closed: "neutral",
  cancelled: "neutral",
};
export const ASSET_TONE = { in_stock: "info", assigned: "success", in_repair: "warning", retired: "neutral" } as const;
