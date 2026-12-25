"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";
import { completionBody } from "@/lib/field-offline";

/** Module 77 — server actions; Django checks rights, states and rules. */
const str = (f: FormData, k: string) => String(f.get(k) ?? "").trim();
const opt = (f: FormData, k: string) => str(f, k) || null;
const path = (f: FormData) => `/field/interventions/${encodeURIComponent(str(f, "id"))}`;

async function run(fn: () => Promise<unknown>): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("field.done") };
}

/** Local date + time of a form → ISO string with the browser's offset (sent by the form). */
function when(f: FormData, date: string, time: string): string | null {
  const d = str(f, date);
  const t = str(f, time);
  if (!d || !t) return null;
  return `${d}T${t}:00${str(f, "tz")}`;
}

/** A01 — request, then open the sheet. A new site is created from its name and city when none is chosen. */
export async function requestIntervention(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    const siteId = opt(form, "site_id");
    id = (
      await request<{ id: string }>("POST", "/field/interventions", {
        entity_id: str(form, "entity_id"),
        customer_id: str(form, "customer_id"),
        type_id: str(form, "type_id"),
        title: str(form, "title"),
        description: str(form, "description"),
        priority: str(form, "priority") || "normal",
        wanted_by: opt(form, "wanted_by"),
        ...(siteId
          ? { site_id: siteId }
          : {
              site: { name: str(form, "site_name"), city: str(form, "site_city"), address: str(form, "site_address") },
            }),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/field/${id}`);
}

/** Sites of a customer, for the request form (no personal fields). */
export async function customerSiteOptions(entity: number, customer: string) {
  if (!customer) return [];
  return request<{ id: string; name: string; city: string }[]>(
    "GET",
    `/field/customer-sites?entity=${entity}&customer=${encodeURIComponent(customer)}`,
  ).catch(() => []);
}

/** A02/A03 — schedule or reschedule. */
export async function scheduleIntervention(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `${path(form)}/schedule`, {
      technician_id: str(form, "technician_id"),
      start: when(form, "date", "time"),
      end: when(form, "date", "end_time"),
    }),
  );
}

/** A04, A05, A10, A11 — `action` names the endpoint. */
export async function fieldStep(_prev: FormState, form: FormData): Promise<FormState> {
  const action = str(form, "action");
  const body: Record<string, unknown> = {};
  if (action === "arrive") Object.assign(body, { latitude: opt(form, "latitude"), longitude: opt(form, "longitude") });
  if (action === "validate") body.billable = form.get("billable") === "on";
  if (action === "cancel") body.reason = str(form, "reason");
  if (action === "fail-visit")
    Object.assign(body, { reason_id: str(form, "reason_id"), comment: str(form, "comment") });
  return run(() => request("POST", `${path(form)}/${action}`, body));
}

/** A07–A09 — report, checklist, parts (optionally linked to a product), signature or absence. */
export async function completeIntervention(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `${path(form)}/complete`, completionBody(form)));
}

/** Offline mode — one queued action sent when the network is back (with its real time). */
export async function replayFieldAction(
  id: string,
  action: "start-travel" | "arrive" | "complete",
  body: Record<string, unknown>,
): Promise<{ ok: true } | { ok: false; error: string; final: boolean }> {
  try {
    await request("POST", `/field/interventions/${encodeURIComponent(id)}/${action}`, body);
    return { ok: true };
  } catch (err) {
    const state = await toFormState(err);
    const message = Object.values(state.fields ?? {})[0]?.[0] ?? state.error ?? "";
    // network still down (fetch TypeError) → retry later; refused by Django (state, rights, rules) → final
    return { ok: false, error: message, final: !(err instanceof TypeError) };
  }
}

/** F01 — site. */
export async function saveSite(_prev: FormState, form: FormData): Promise<FormState> {
  const body = {
    name: str(form, "name"),
    address: str(form, "address"),
    city: str(form, "city"),
    latitude: opt(form, "latitude"),
    longitude: opt(form, "longitude"),
    phone: str(form, "phone"),
    access_notes: str(form, "access_notes"),
  };
  const id = str(form, "id");
  return run(() =>
    id
      ? request("PATCH", `/field/sites/${encodeURIComponent(id)}`, body)
      : request("POST", "/field/sites", {
          ...body,
          entity_id: str(form, "entity_id"),
          customer_id: str(form, "customer_id"),
        }),
  );
}

/** F03 — technician. */
export async function saveTechnician(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/field/technicians", {
      entity_id: str(form, "entity_id"),
      user_id: str(form, "user_id"),
      unit_id: opt(form, "unit_id"),
      skills: str(form, "skills"),
      color: str(form, "color"),
      is_active: form.get("is_active") === "on",
    }),
  );
}

/** F02 — create or update an intervention type (by code) with its checklist: one point per line,
 * "?" at the end = yes/no point, "#" = number, otherwise free text; "*" at the start = mandatory. */
export async function saveType(_prev: FormState, form: FormData): Promise<FormState> {
  const checklist = str(form, "checklist")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .map((line) => {
      const required = line.startsWith("*");
      let label = line.replace(/^\*\s*/, "");
      let kind = "text";
      if (label.endsWith("?")) kind = "bool";
      else if (label.endsWith("#")) {
        kind = "number";
        label = label.slice(0, -1).trim();
      }
      return { label, kind, required };
    });
  const label = str(form, "label");
  return run(() =>
    request("POST", "/field/types", {
      entity_id: str(form, "entity_id"),
      code: str(form, "code"),
      labels: { fr: label, en: label },
      prefix: str(form, "prefix"),
      hourly_rate: str(form, "hourly_rate"),
      kind: str(form, "kind"),
      duration_minutes: opt(form, "duration_minutes"),
      skill: str(form, "skill"),
      requires_signature: form.get("requires_signature") === "on",
      is_active: form.get("is_active") !== "off",
      checklist,
    }),
  );
}
