"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 35 — server actions: one call per service of modules/maintenance; Django checks everything. */
const nulls = (o: Record<string, unknown>, keys: string[]) => {
  for (const k of keys) if (o[k] === "") o[k] = null;
  return o;
};

/** A01 — signal a failure. */
export async function createRequest(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(formObject(form, ["entity_id", "description", "equipment_id", "urgency", "detection"]), [
    "equipment_id",
  ]);
  try {
    await request("POST", "/maintenance/requests", data);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("maintenance.request.sent") };
}

/** A02 / A03 — triage. */
export async function triageRequest(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id") ?? ""));
  const action = String(form.get("action") ?? "");
  let woId: string | null = null;
  try {
    if (action === "accept") {
      woId = (await request<{ id: string }>("POST", `/maintenance/requests/${id}/accept`, {})).id;
    } else {
      await request("POST", `/maintenance/requests/${id}/reject`, { reason: String(form.get("reason") ?? "") });
    }
  } catch (err) {
    return toFormState(err);
  }
  if (woId) redirect(`/maintenance/work-orders/${woId}`);
  refresh();
  return { ok: (await getT()).t("maintenance.done") };
}

/** A18 — create a work order. */
export async function createWorkOrder(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, ["entity_id", "title", "kind", "equipment_id", "description", "priority", "due_on"]),
    ["equipment_id", "due_on"],
  );
  let id: string;
  try {
    id = (await request<{ id: string }>("POST", "/maintenance/work-orders", data)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/maintenance/work-orders/${id}`);
}

const BODY: Record<string, (f: FormData) => Record<string, unknown>> = {
  plan: (f) => ({
    technician_id: String(f.get("technician_id") ?? ""),
    planned_start: String(f.get("planned_start") ?? ""),
  }),
  start: () => ({}),
  resume: () => ({}),
  validate: () => ({}),
  hold: (f) => ({ reason: String(f.get("reason") ?? "") }),
  cancel: (f) => ({ reason: String(f.get("reason") ?? "") }),
  reopen: (f) => ({ reason: String(f.get("reason") ?? "") }),
  complete: (f) =>
    nulls(
      formObject(f, [
        "report",
        "failure_mode_id",
        "failure_cause_id",
        "remedy_id",
        "downtime_minutes",
        "inspection_result",
        "certificate_ref",
      ]),
      ["failure_mode_id", "failure_cause_id", "remedy_id", "downtime_minutes"],
    ),
  labor: (f) => ({ minutes: String(f.get("minutes") ?? "") }),
  operations: (f) => ({ label: String(f.get("label") ?? ""), mandatory: f.get("mandatory") === "on" }),
};

/** A04–A11, A17 — the button's `action` names the transition. */
export async function workOrderAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id") ?? ""));
  const action = String(form.get("action") ?? "");
  const { t } = await getT();
  try {
    if (action === "record") {
      const op = encodeURIComponent(String(form.get("op") ?? ""));
      await request("POST", `/maintenance/work-orders/${id}/operations/${op}/record`, {
        done: form.get("done") === "true",
        measure: String(form.get("measure") ?? ""),
      });
    } else if (action in BODY) {
      await request("POST", `/maintenance/work-orders/${id}/${action}`, BODY[action](form));
    } else {
      return { error: t("errors.generic") };
    }
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("maintenance.done") };
}

/** A15 — create an equipment. */
export async function createEquipment(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, [
      "entity_id",
      "name",
      "type_id",
      "site_id",
      "manufacturer",
      "model_ref",
      "serial_number",
      "commissioned_on",
      "warranty_until",
    ]),
    ["commissioned_on", "warranty_until"],
  );
  let id: string;
  try {
    id = (await request<{ id: string }>("POST", "/maintenance/equipment", data)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/maintenance/equipment/${id}`);
}

/** A14 — meter reading. */
export async function recordReading(_prev: FormState, form: FormData): Promise<FormState> {
  const eq = encodeURIComponent(String(form.get("equipment_id") ?? ""));
  const meter = encodeURIComponent(String(form.get("meter_id") ?? ""));
  try {
    await request("POST", `/maintenance/equipment/${eq}/meters/${meter}/readings`, {
      value: String(form.get("value") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("maintenance.done") };
}

/* ---- configuration (admin) ---- */
async function admin(call: () => Promise<unknown>): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("maintenance.done") };
}

const REF_KINDS = ["equipment-types", "failure-modes", "failure-causes", "remedies"];

export async function addReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind"));
  if (!REF_KINDS.includes(kind)) return { error: "?" };
  const o = formObject(form, ["entity_id", "code", "label", "prefix", "default_criticality", "meter_unit"]);
  const body =
    kind === "equipment-types"
      ? { ...o, labels: { fr: o.label, en: o.label }, order: 0, is_active: true, spec_fields: [] }
      : o;
  return admin(() => request("POST", `${BASE_ADMIN}/references/${kind}`, body));
}

export async function toggleReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind"));
  if (!REF_KINDS.includes(kind)) return { error: "?" };
  const id = encodeURIComponent(String(form.get("id")));
  return admin(() => request("POST", `${BASE_ADMIN}/references/${kind}/${id}/toggle`, {}));
}

export async function addSite(_p: FormState, form: FormData): Promise<FormState> {
  return admin(() =>
    request("POST", `${BASE_ADMIN}/sites`, formObject(form, ["entity_id", "code", "name", "unit_id", "address"])),
  );
}

export async function addSparePart(_p: FormState, form: FormData): Promise<FormState> {
  return admin(() =>
    request("POST", `${BASE_ADMIN}/spare-parts`, formObject(form, ["entity_id", "code", "name", "unit", "unit_cost"])),
  );
}

export async function addTaskList(_p: FormState, form: FormData): Promise<FormState> {
  const steps = String(form.get("steps") ?? "")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)
    .map((label) => ({ label: label.replace(/\s*\[mesure\]$/i, ""), expects_measure: /\[mesure\]$/i.test(label) }));
  return admin(() =>
    request("POST", `${BASE_ADMIN}/task-lists`, {
      ...formObject(form, ["entity_id", "name", "estimated_minutes"]),
      steps,
    }),
  );
}

export async function addPlan(_p: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, [
      "entity_id",
      "name",
      "kind",
      "equipment_id",
      "trigger",
      "interval_days",
      "task_list_id",
      "last_done_on",
      "inspection_body",
    ]),
    ["interval_days", "task_list_id", "last_done_on"],
  );
  return admin(() => request("POST", `${BASE_ADMIN}/plans`, data));
}

export async function generatePreventive(_p: FormState, form: FormData): Promise<FormState> {
  let created: string[] = [];
  try {
    created = (
      await request<{ created: string[] }>("POST", `${BASE_ADMIN}/plans/generate`, formObject(form, ["entity_id"]))
    ).created;
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("maintenance.config.generated", { count: created.length }) };
}

const BASE_ADMIN = "/maintenance";
