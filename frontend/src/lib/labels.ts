import { intlLocale } from "@/i18n";

import type { MailStatus } from "./api";

export type Tone = "neutral" | "brand" | "success" | "warning" | "danger" | "info";

/** Badge colour of each state (labels come from i18n: mail.status.<state>). */
export const MAIL_STATUS_TONE: Record<MailStatus, Tone> = {
  registered: "neutral",
  assigned: "info",
  in_progress: "brand",
  answered: "success",
  closed: "neutral",
  dismissed: "warning",
};

/** State order shown in the status bar (docs/05-etats.md). */
export const MAIL_FLOW: MailStatus[] = ["registered", "assigned", "in_progress", "answered", "closed"];

export const MAIL_CHANNELS = ["post", "email", "hand", "courier"] as const;

/** ISO date (YYYY-MM-DD) → "29 nov. 2026"; parsed as a calendar date, not UTC midnight. */
export function formatDate(iso: string | null | undefined, locale: string): string {
  if (!iso) return "—";
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Intl.DateTimeFormat(intlLocale(locale), { day: "2-digit", month: "short", year: "numeric" }).format(
    new Date(y, m - 1, d),
  );
}

export function formatDateTime(iso: string | null | undefined, locale: string, timeZone?: string): string {
  if (!iso) return "—";
  return new Intl.DateTimeFormat(intlLocale(locale), { dateStyle: "medium", timeStyle: "short", timeZone }).format(
    new Date(iso),
  );
}

/** Today in the server's local calendar, as YYYY-MM-DD. */
export const today = () => new Date().toLocaleDateString("sv-SE");

/** Badge colour of each task state (labels: tasks.status.<state>). */
export const TASK_STATUS_TONE: Record<"todo" | "in_progress" | "done" | "cancelled", Tone> = {
  todo: "neutral",
  in_progress: "brand",
  done: "success",
  cancelled: "warning",
};

export const TASK_PRIORITY_TONE: Record<"low" | "normal" | "high", Tone> = {
  low: "neutral",
  normal: "info",
  high: "danger",
};

/** Badge colour of each project state (labels: projects.status.<state>). */
export const PROJECT_STATUS_TONE: Record<"draft" | "active" | "on_hold" | "closed" | "cancelled", Tone> = {
  draft: "neutral",
  active: "brand",
  on_hold: "warning",
  closed: "success",
  cancelled: "danger",
};

/** Badge colour of each milestone state (labels: projects.milestoneStatus.<state>). */
export const MILESTONE_STATUS_TONE: Record<"pending" | "reached" | "missed", Tone> = {
  pending: "neutral",
  reached: "success",
  missed: "danger",
};

export const DOCUMENT_STATUS_TONE: Record<"active" | "closed" | "destroyed" | "kept", Tone> = {
  active: "brand",
  closed: "neutral",
  destroyed: "danger",
  kept: "success",
};

/** 1536 → "1,5 Ko" */
export function formatSize(bytes: number, locale: string): string {
  const units = locale.startsWith("fr") ? ["o", "Ko", "Mo", "Go"] : ["B", "KB", "MB", "GB"];
  let n = bytes;
  let i = 0;
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024;
    i++;
  }
  return `${new Intl.NumberFormat(intlLocale(locale), { maximumFractionDigits: i ? 1 : 0 }).format(n)} ${units[i]}`;
}
