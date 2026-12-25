"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

const s = (form: FormData, k: string) => String(form.get(k) ?? "").trim();
const id = (form: FormData, k = "id") => encodeURIComponent(s(form, k));
const opt = (v: string) => v || undefined;
const all = (form: FormData, k: string) => form.getAll(k).map(String).filter(Boolean);

async function run(
  call: () => Promise<unknown>,
  done?: (out: unknown) => Promise<string> | string,
): Promise<FormState> {
  let out: unknown;
  try {
    out = await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: done ? await done(out) : (await getT()).t("ohs.saved") };
}

const post = (path: string, body: Record<string, unknown>) => request("POST", path, body);

// ── Incidents (F04–F07) ────────────────────────────────────────────────────────────────────
export async function reportIncident(_p: FormState, form: FormData): Promise<FormState> {
  let created: { id: string } | undefined;
  const state = await run(async () => {
    created = (await post("/ohs/incidents", {
      entity_id: s(form, "entity_id"),
      kind: s(form, "kind"),
      site_id: s(form, "site_id"),
      zone_id: opt(s(form, "zone_id")),
      occurred_at: s(form, "occurred_at"),
      title: s(form, "title"),
      description: s(form, "description"),
      immediate_measures: s(form, "immediate_measures"),
    })) as { id: string };
  });
  if (created) redirect(`/ohs/incidents/${created.id}`);
  return state;
}

export async function incidentStep(_p: FormState, form: FormData): Promise<FormState> {
  const step = s(form, "step");
  const body: Record<string, unknown> = {};
  for (const k of [
    "employee_id",
    "external_name",
    "injury",
    "body_part",
    "lost_days",
    "sick_leave_from",
    "sick_leave_to",
    "medical_note",
    "name",
    "contact",
    "statement",
    "investigator_id",
    "findings",
    "declared_on",
    "reference",
    "reason",
    "title",
    "kind",
    "owner_employee_id",
    "due_on",
  ]) {
    const v = s(form, k);
    if (v) body[k] = v;
  }
  return run(() => post(`/ohs/incidents/${id(form)}/${encodeURIComponent(step)}`, body));
}

/** The cause tree is sent whole: the existing causes, plus the new one, minus a removed one. */
export async function saveCause(_p: FormState, form: FormData): Promise<FormState> {
  const current = JSON.parse(s(form, "causes") || "[]") as { id: string; label: string; parent: string | null }[];
  const remove = s(form, "remove");
  let causes = current;
  if (remove) {
    const drop = new Set([remove]);
    let grew = true;
    while (grew) {
      grew = false;
      for (const c of causes)
        if (c.parent && drop.has(c.parent) && !drop.has(c.id)) {
          drop.add(c.id);
          grew = true;
        }
    }
    causes = causes.filter((c) => !drop.has(c.id));
  } else {
    const label = s(form, "label");
    const next = `c${Math.max(0, ...causes.map((c) => Number(c.id.replace(/\D/g, "")) || 0)) + 1}`;
    causes = [...causes, { id: next, label, parent: s(form, "parent") || null }];
  }
  return run(() => post(`/ohs/incidents/${id(form)}/investigation`, { causes }));
}

export async function updateVictim(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post(`/ohs/victims/${id(form)}`, {
      lost_days: opt(s(form, "lost_days")),
      sick_leave_to: opt(s(form, "sick_leave_to")),
    }),
  );
}

// ── Hazards (F02–F03) ──────────────────────────────────────────────────────────────────────
const hazardBody = (form: FormData) => ({
  entity_id: s(form, "entity_id"),
  site_id: s(form, "site_id"),
  zone_id: opt(s(form, "zone_id")),
  category_id: s(form, "category_id"),
  activity: s(form, "activity"),
  description: s(form, "description"),
  exposed: s(form, "exposed") || 0,
  severity: s(form, "severity"),
  probability: s(form, "probability"),
  existing_measures: s(form, "existing_measures"),
  residual_severity: opt(s(form, "residual_severity")),
  residual_probability: opt(s(form, "residual_probability")),
});

export async function saveHazard(_p: FormState, form: FormData): Promise<FormState> {
  const pk = s(form, "id");
  return run(() => post(pk ? `/ohs/hazards/${encodeURIComponent(pk)}` : "/ohs/hazards", hazardBody(form)));
}

export async function hazardStep(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post(`/ohs/hazards/${id(form)}/${encodeURIComponent(s(form, "step"))}`, {
      title: s(form, "title"),
      kind: s(form, "kind") || "preventive",
      owner_employee_id: opt(s(form, "owner_employee_id")),
      due_on: opt(s(form, "due_on")),
    }),
  );
}

// ── PPE (F09) ──────────────────────────────────────────────────────────────────────────────
export async function issuePpe(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post("/ohs/ppe", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      item_id: s(form, "item_id"),
      size: s(form, "size"),
      quantity: s(form, "quantity") || 1,
      issued_on: opt(s(form, "issued_on")),
      note: s(form, "note"),
    }),
  );
}

export async function ppeStep(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => post(`/ohs/ppe/${id(form)}/${encodeURIComponent(s(form, "step"))}`, { note: s(form, "note") }));
}

// ── Inspections (F10) ──────────────────────────────────────────────────────────────────────
export async function planInspection(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post("/ohs/inspections", {
      entity_id: s(form, "entity_id"),
      site_id: s(form, "site_id"),
      zone_id: opt(s(form, "zone_id")),
      template_id: s(form, "template_id"),
      planned_on: s(form, "planned_on"),
      inspector_id: opt(s(form, "inspector_id")),
    }),
  );
}

export async function inspectionStep(_p: FormState, form: FormData): Promise<FormState> {
  const body: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) if (typeof v === "string" && !k.startsWith("$")) body[k] = v;
  return run(() => post(`/ohs/inspections/${id(form)}/${encodeURIComponent(s(form, "step"))}`, body));
}

// ── Permits (F11) ──────────────────────────────────────────────────────────────────────────
export async function requestPermit(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post("/ohs/permits", {
      entity_id: s(form, "entity_id"),
      ptype_id: s(form, "ptype_id"),
      site_id: s(form, "site_id"),
      zone_id: opt(s(form, "zone_id")),
      work: s(form, "work"),
      contractor: s(form, "contractor"),
      valid_from: s(form, "valid_from"),
      valid_to: s(form, "valid_to"),
      worker_ids: all(form, "worker_ids"),
    }),
  );
}

export async function permitStep(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    post(`/ohs/permits/${id(form)}/${encodeURIComponent(s(form, "step"))}`, {
      precautions: all(form, "precautions"),
      reason: s(form, "reason"),
      note: s(form, "note"),
    }),
  );
}

// ── Configuration (F14–F15) ────────────────────────────────────────────────────────────────
export async function saveReference(_p: FormState, form: FormData): Promise<FormState> {
  const flags = form.getAll("is_active").map(String);
  const body: Record<string, unknown> = { is_active: flags.length === 0 || flags.includes("on") };
  for (const k of [
    "entity_id",
    "kind",
    "code",
    "name",
    "address",
    "category",
    "standard",
    "sizes",
    "renewal_months",
    "items",
    "qualifications",
    "checklist",
    "max_hours",
  ]) {
    if (form.has(k)) body[k] = s(form, k);
  }
  return run(() => post("/ohs/references", body));
}

export async function saveZone(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => post(`/ohs/sites/${id(form)}/zones`, { code: s(form, "code"), name: s(form, "name") }));
}

export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () => post("/ohs/config/defaults", { entity_id: s(form, "entity_id") }),
    (out) => {
      const parts = Object.entries(out as Record<string, number>).map(([k, v]) => `${k} ${v}`);
      return parts.length ? `${t("ohs.installed")} : ${parts.join(", ")}` : t("ohs.nothingToInstall");
    },
  );
}

export async function saveSetting(_p: FormState, form: FormData): Promise<FormState> {
  const type = s(form, "type");
  const raw = s(form, "value");
  const value = type === "boolean" ? form.get("value") === "on" : type === "integer" ? Number(raw) : raw;
  return run(() =>
    request("PATCH", `/ohs/config?entity=${encodeURIComponent(s(form, "entity_id"))}`, {
      key: s(form, "key"),
      value,
    }),
  );
}

// ── Attachments (F16) ──────────────────────────────────────────────────────────────────────
export async function uploadAttachment(_p: FormState, form: FormData): Promise<FormState> {
  const body = new FormData();
  const file = form.get("file");
  if (file instanceof File && file.size > 0) body.set("file", file);
  body.set("title", s(form, "title"));
  if (form.get("medical") === "on") body.set("medical", "1");
  const kind = s(form, "kind");
  if (!["incidents", "hazards", "inspections"].includes(kind)) return { error: "?" };
  return run(() => upload(`/ohs/${kind}/${id(form)}/attachments`, body));
}

export async function deleteAttachment(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/ohs/attachments/${id(form)}`));
}
