import Link from "next/link";

import { Badge } from "@/components/ui";
import type { FieldMeta, Row } from "@/lib/apps";
import type { AppsText } from "@/lib/apps-text";

export const STATE_TONE: Record<string, "neutral" | "info" | "success" | "warning" | "danger"> = {
  draft: "neutral",
  planned: "neutral",
  quote: "neutral",
  received: "info",
  booked: "info",
  open: "info",
  confirmed: "info",
  posted: "info",
  active: "success",
  paid: "success",
  done: "success",
  delivered: "success",
  closed: "neutral",
  completed: "success",
  validated: "success",
  ready: "success",
  published: "success",
  partial: "warning",
  waiting: "warning",
  pending: "warning",
  diagnosed: "warning",
  suspended: "warning",
  trial: "warning",
  lapsed: "warning",
  cancelled: "danger",
  refused: "danger",
  void: "danger",
  failed: "danger",
  terminated: "danger",
  expired: "danger",
  no_show: "danger",
  unrepairable: "danger",
  abandoned: "danger",
};

/** Display of one field value: choice label, link to the linked record, money, date, yes/no. */
export function Value({
  f,
  row,
  text,
  locale,
  module,
  moduleBase,
}: {
  f: FieldMeta;
  row: Row;
  text: AppsText;
  locale: string;
  /** Module on screen: its records open under `moduleBase`, those of other modules under /apps. */
  module?: string;
  moduleBase: string;
}) {
  const v = row[f.name];
  if (v === null || v === undefined || v === "") return <span className="text-muted">—</span>;
  const intl = locale === "en" ? "en-GB" : "fr-FR";
  if (f.type === "choice") {
    const label = f.choices?.find((c) => c.value === v)?.label ?? String(v);
    if (f.field === "state" || f.field === "status" || f.field === "housekeeping" || f.field === "kitchen_state")
      return <Badge tone={STATE_TONE[String(v)] ?? "neutral"}>{label}</Badge>;
    return <>{label}</>;
  }
  if (f.type === "relation") {
    const label = String(row[`${f.field}_label`] ?? v);
    const rel = f.related;
    if (rel?.module) {
      const slug = rel.endpoint.split("/")[1];
      return (
        <Link href={`${rel.module === module ? moduleBase : `/apps/${rel.module}`}/${slug}/${v}`} className="text-brand hover:underline">
          {label}
        </Link>
      );
    }
    if (rel?.endpoint === "contacts")
      return (
        <Link href={`/contacts/${v}`} className="text-brand hover:underline">
          {label}
        </Link>
      );
    if (rel?.endpoint === "products/items")
      return (
        <Link href={`/products/${v}`} className="text-brand hover:underline">
          {label}
        </Link>
      );
    return <>{label}</>;
  }
  if (f.type === "boolean") return <>{v ? text.yes : text.no}</>;
  if (f.type === "decimal") {
    const n = Number(v);
    return <span className="tabular-nums">{Number.isNaN(n) ? String(v) : n.toLocaleString(intl)}</span>;
  }
  if (f.type === "date") return <>{new Date(`${v}T00:00:00`).toLocaleDateString(intl)}</>;
  if (f.type === "datetime")
    return <>{new Date(String(v)).toLocaleString(intl, { dateStyle: "short", timeStyle: "short" })}</>;
  if (f.type === "json") return <code className="text-xs">{JSON.stringify(v)}</code>;
  return <>{String(v)}</>;
}
