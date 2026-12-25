"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

const enc = (v: FormDataEntryValue | null) => encodeURIComponent(String(v ?? ""));

const blankToNull = (o: Record<string, unknown>) => {
  for (const k of Object.keys(o)) if (o[k] === "") o[k] = null;
  return o;
};

async function run(call: () => Promise<unknown>): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("hr.saved") };
}

/** F03 — create an employee (duplicates must be confirmed: RG04). */
export async function createEmployee(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(
    formObject(form, [
      "entity_id",
      "employee_type_id",
      "last_name",
      "first_names",
      "sex",
      "birth_date",
      "nationality",
      "phone",
      "work_email",
    ]),
  );
  data.confirm_not_duplicate = form.get("confirm_not_duplicate") === "on";
  let id: string;
  try {
    id = (await request<{ id: string }>("POST", "/hr/employees", data)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/hr/${id}`);
}

/** F06 — draft contract for the employee. */
export async function createContract(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(
    formObject(form, ["contract_type_id", "job_id", "unit_id", "starts_on", "ends_on", "base_salary", "weekly_hours"]),
  );
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/contracts`, data));
}

/** F06 / F10 / F14 — one transition, named by the button's `action` value. */
export async function contractAction(_prev: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action") ?? "");
  const body: Record<string, unknown> =
    action === "sign"
      ? { date: new Date().toISOString().slice(0, 10) }
      : action === "cancel"
        ? { reason: String(form.get("reason") ?? "") }
        : {};
  if (!["sign", "cancel", "hire", "confirm-probation"].includes(action)) return { error: "?" };
  return run(() => request("POST", `/hr/contracts/${enc(form.get("id"))}/${action}`, body));
}

/** F14 — open an exit. */
export async function startExit(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(formObject(form, ["reason_id", "effective_on", "motive"]));
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/exits`, data));
}

/** F10 — tick a checklist item. */
export async function checkItem(form: FormData) {
  try {
    await request("POST", `/hr/checklist-items/${enc(form.get("id"))}/check`, {});
  } catch {
    // The file page shows the item unchanged.
  }
  refresh();
}

// ── Transitions of docs/05-etats.md: one action, the target kind and action are whitelisted. ──
const TRANSITIONS: Record<string, string[]> = {
  amendments: ["approve", "sign", "cancel"],
  movements: ["approve", "reject", "cancel"],
  exits: ["notify", "approve", "cancel"],
  suspensions: ["resume"],
  contracts: ["sign", "cancel", "hire", "confirm-probation", "renew-probation"],
};

export async function hrTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind") ?? "");
  const action = String(form.get("action") ?? "");
  if (!TRANSITIONS[kind]?.includes(action)) return { error: (await getT()).t("errors.generic") };
  const body = { reason: String(form.get("reason") ?? ""), date: form.get("date") || null };
  return run(() => request("POST", `/hr/${kind}/${enc(form.get("id"))}/${action}`, body));
}

/** F07 — amendment on a contract. */
export async function createAmendment(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(
    formObject(form, ["kind", "effective_on", "base_salary", "category", "step", "weekly_hours", "ends_on", "note"]),
  );
  return run(() => request("POST", `/hr/contracts/${enc(form.get("contract_id"))}/amendments`, data));
}

/** F08 — suspension of a contract. */
export async function suspendContract(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(formObject(form, ["reason_id", "starts_on", "planned_end", "note"]));
  return run(() => request("POST", `/hr/contracts/${enc(form.get("contract_id"))}/suspend`, data));
}

/** F11 — career movement. */
export async function createMovement(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(
    formObject(form, [
      "kind",
      "effective_on",
      "ends_on",
      "unit_id",
      "job_id",
      "category",
      "step",
      "base_salary",
      "reason",
    ]),
  );
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/movements`, data));
}

/** F16 — upload a document (multipart; only expected fields reach Django). */
export async function uploadDocument(_prev: FormState, form: FormData): Promise<FormState> {
  const out = new FormData();
  for (const f of ["document_type_id", "file", "reference", "issued_on", "expires_on"]) {
    const v = form.get(f);
    if (v instanceof File) {
      if (v.size > 0) out.append(f, v, v.name);
    } else if (v) out.append(f, v);
  }
  return run(() => upload(`/hr/employees/${enc(form.get("employee_id"))}/documents`, out));
}

export async function deleteDocument(form: FormData) {
  try {
    await request("DELETE", `/hr/documents/${enc(form.get("id"))}`);
  } catch {
    // The file page shows the document unchanged.
  }
  refresh();
}

/** F01 — add a row to a reference list. Fields are sent as typed; checkboxes become booleans. */
export async function saveReference(_prev: FormState, form: FormData): Promise<FormState> {
  const prefix = String(form.get("prefix") ?? "");
  if (!/^[a-z-]+$/.test(prefix)) return { error: (await getT()).t("errors.generic") };
  const data: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (k === "prefix" || !/^[a-z_]+$/.test(k) || typeof v !== "string") continue;
    if (k.startsWith("bool_")) data[k.slice(5)] = v === "on";
    else if (v !== "") data[k] = v;
  }
  return run(() => request("POST", `/hr/config/${prefix}`, data));
}

/** F01 — change a row in place (unchecked boxes are sent as false). */
export async function updateReference(_prev: FormState, form: FormData): Promise<FormState> {
  const prefix = String(form.get("prefix") ?? "");
  const id = String(form.get("id") ?? "");
  const { LISTS } = await import("./config/lists");
  const spec = LISTS.find((l) => l.prefix === prefix);
  if (!spec?.editable) return { error: (await getT()).t("errors.generic") };
  const data: Record<string, unknown> = {};
  for (const input of spec.inputs) {
    if (input.kind === "bool") data[input.name] = form.get(`bool_${input.name}`) === "on";
    else {
      const v = String(form.get(input.name) ?? "");
      data[input.name] = v === "" ? null : v;
    }
  }
  return run(() => request("PATCH", `/hr/config/${prefix}/${encodeURIComponent(id)}`, data));
}

export async function deleteReference(form: FormData) {
  const prefix = String(form.get("prefix") ?? "");
  if (/^[a-z-]+$/.test(prefix)) {
    try {
      await request("DELETE", `/hr/config/${prefix}/${enc(form.get("id"))}`);
    } catch {
      // A used row stays listed.
    }
  }
  refresh();
}

/** F10 — add or remove a checklist template line. */
export async function checklistItem(_prev: FormState, form: FormData): Promise<FormState> {
  const body = form.get("remove")
    ? { remove: form.get("remove") }
    : { label: form.get("label"), due_days: form.get("due_days") || 0, code: form.get("code") ?? "" };
  return run(() => request("POST", `/hr/config/checklist-templates/${enc(form.get("template"))}/items`, body));
}

/** F20 — delegate an HR scope (unit) to a user. */
export async function saveScope(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(formObject(form, ["user_id", "unit_id", "valid_from", "valid_until"]));
  data.include_children = form.get("include_children") === "on";
  return run(() => request("POST", `/hr/config/scopes?entity=${enc(form.get("entity_id"))}`, data));
}

/** F04 — dependants and emergency contacts. */
export async function saveDependent(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(
    formObject(form, [
      "relation",
      "last_name",
      "first_names",
      "sex",
      "birth_date",
      "dependent_from",
      "dependent_until",
    ]),
  );
  data.in_school = form.get("in_school") === "on";
  data.disabled = form.get("disabled") === "on";
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/dependents`, data));
}

export async function saveEmergencyContact(_prev: FormState, form: FormData): Promise<FormState> {
  const data = formObject(form, ["name", "relation", "phone"]);
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/emergency-contacts`, data));
}

export async function removeFamilyRow(form: FormData) {
  const kind = form.get("kind") === "contact" ? "contact" : "dependent";
  const path = kind === "contact" ? "remove-emergency-contact" : "remove-dependent";
  try {
    await request("POST", `/hr/employees/${enc(form.get("employee_id"))}/${path}`, {
      [kind === "contact" ? "contact_id" : "dependent_id"]: form.get("id"),
    });
  } catch {
    // The row stays listed.
  }
  refresh();
}

/** F12 — acting (interim) on a unit / position; end it. */
export async function startActing(_prev: FormState, form: FormData): Promise<FormState> {
  const data = blankToNull(formObject(form, ["position", "starts_on", "ends_on", "note"]));
  // The select carries "unit:position" (position optional): the API wants both ids.
  const [unit, position] = String(data.position ?? "").split(":");
  delete data.position;
  data.unit_id = unit || null;
  data.position_id = position || null;
  return run(() => request("POST", `/hr/employees/${enc(form.get("employee_id"))}/acting`, data));
}

export async function endActing(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/hr/assignments/${enc(form.get("id"))}/end-acting`, { date: form.get("date") || null }),
  );
}

export async function toggleReference(form: FormData) {
  const prefix = String(form.get("prefix") ?? "");
  if (/^[a-z-]+$/.test(prefix)) {
    try {
      await request("POST", `/hr/config/${prefix}/${enc(form.get("id"))}/archive`, {
        active: form.get("active") === "true",
      });
    } catch {
      // Unchanged row tells the user.
    }
  }
  refresh();
}

/** T11 — install the missing defaults. */
export async function installDefaults(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/hr/config/defaults", { entity_id: form.get("entity_id") }));
}

/** F17 — freeze the staff register. */
export async function freezeRegister(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/hr/register?entity=${enc(form.get("entity_id"))}`, {}));
}

/** « Mon espace » — link the employee file to a user account (or unlink it with an empty choice). */
export async function linkAccount(_prev: FormState, form: FormData): Promise<FormState> {
  const raw = String(form.get("user_id") ?? "");
  return run(() =>
    request("PATCH", `/hr/employees/${enc(form.get("employee_id"))}`, {
      user_id: raw ? Number(raw) : null,
      reason: "Lien au compte utilisateur",
    }),
  );
}
