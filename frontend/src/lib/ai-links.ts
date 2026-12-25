import { APPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";

/**
 * The AI cites records as `@module/resource/id` (module 140): a few characters for the model, a real link on
 * screen. A record opens on its own page when the module has one, else on the module's home.
 */
const DETAIL: Record<string, string> = {
  "archives/documents": "/archives/:id",
  "calendar/events": "/calendar/:id",
  "tasks/tasks": "/tasks/:id",
  "contacts/contacts": "/contacts/:id",
  "correspondence/mails": "/mail/:id",
  "projects/projects": "/projects/:id",
  "legal/matters": "/legal/:id",
  "helpdesk/tickets": "/helpdesk/tickets/:id",
  "maintenance/equipment": "/maintenance/equipment/:id",
  "maintenance/work-orders": "/maintenance/work-orders/:id",
  "fleet/vehicles": "/fleet/vehicles/:id",
  "fleet/deliveries": "/fleet/deliveries/:id",
  "fleet/rounds": "/fleet/rounds/:id",
  "products/items": "/products/:id",
  "dashboards/boards": "/dashboards/:id",
  "budgets/budgets": "/budgets/:id",
  "treasury/accounts": "/treasury/:id",
  "accounting/entries": "/accounting/entries/:id",
  "payroll/payslips": "/payroll/payslips/:id",
  "quality/nonconformities": "/quality/nc/:id",
  "quality/reviews": "/quality/reviews/:id",
  "field_service/field/interventions": "/field/:id",
  "internal_audit/internal-audit/audits": "/internal-audit/:id",
  "chat/channels": "/chat?channel=:id",
  "chat/messages": "/chat",
};

const CATALOG = new Set(APPS.map((a) => a.module));

/** `archives/documents/12` → `/archives/12`; null when the reference is not a record. */
export function hrefFor(ref: string): string | null {
  const parts = ref.replace(/^@/, "").split("/").filter(Boolean);
  if (parts.length < 3) return null;
  const id = parts.pop() as string;
  const name = parts.join("/");
  const mod = parts[0];
  if (DETAIL[name]) return DETAIL[name].replace(":id", encodeURIComponent(id));
  if (CATALOG.has(mod)) return `/apps/${mod}/${parts.slice(1).join("/")}/${encodeURIComponent(id)}`;
  return MODULE_HREF[mod] ?? null;
}

/** Splits a text into plain parts and record references (`@module/resource/id`). */
export const REF = /@([a-z_]+(?:\/[\w-]+)+\/[0-9a-fA-F-]+)\b/g;
