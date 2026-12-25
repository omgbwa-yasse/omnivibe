import "server-only";

import { request } from "./api";

/** Module 37 Tableaux de bord — rows of modules/dashboards/api/serializers.py. */
export type List<T> = { data: T[]; total: number };
export type Shape = "kpi" | "trend" | "bar" | "line" | "table";
export type Period = "today" | "7d" | "30d" | "month" | "quarter" | "year";
export type DashboardAction = "edit" | "copy" | "archive" | "restore" | "share" | "delete";
export type Num = number | string | null;

export type IndicatorRow = {
  code: string;
  module: string;
  label: string;
  unit: string;
  direction: "up" | "down";
  domain: string;
  shapes: Shape[];
  stock: boolean;
};

export type DashboardRow = {
  id: string;
  entity_id: number;
  name: string;
  owner_id: number;
  owner_name: string | null;
  visibility: "private" | "unit" | "entity";
  unit_id: number | null;
  unit_name: string | null;
  is_entity_default: boolean;
  report_frequency: "" | "weekly" | "monthly";
  report_recipients: string;
  report_last_sent: string | null;
  archived_at: string | null;
  widget_count: number;
  allowed_actions: DashboardAction[];
};

export type WidgetView = {
  id: string;
  indicator: string;
  title: string;
  label: string;
  shape: Shape;
  period: Period;
  width: number;
  unit: string | null;
  direction: "up" | "down" | null;
  status: "ok" | "restricted" | "error" | "unknown";
  value: Num;
  previous: Num;
  target: Num;
  warn_at: Num;
  alert_at: Num;
  series: [string, Num][];
  rows: Record<string, unknown>[];
  tone: "neutral" | "success" | "warning" | "danger";
};

export type DashboardDetail = DashboardRow & { widgets: WidgetView[] };

export type AlertRow = {
  id: string;
  indicator: string;
  indicator_label: string;
  period: Period;
  operator: "gt" | "gte" | "lt" | "lte";
  threshold: string;
  is_active: boolean;
  triggered: boolean;
  last_value: string | null;
  last_checked_at: string | null;
};

export const PERIODS: Period[] = ["today", "7d", "30d", "month", "quarter", "year"];

export const boards = (entity: number, archived = false) =>
  request<List<DashboardRow>>(
    "GET",
    `/dashboards/boards?entity=${entity}&limit=100${archived ? "&archived=true" : ""}`,
  );
export const board = (id: string) => request<DashboardDetail>("GET", `/dashboards/boards/${encodeURIComponent(id)}`);
export const home = (entity: number) => request<{ id: string | null }>("GET", `/dashboards/home?entity=${entity}`);
export const catalogue = (entity: number) =>
  request<{ data: IndicatorRow[] }>("GET", `/dashboards/indicators?entity=${entity}`);
export const alerts = (entity: number) =>
  request<List<AlertRow>>("GET", `/dashboards/alerts?entity=${entity}&limit=100`);
