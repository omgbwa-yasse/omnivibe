"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 134 — server actions; Django checks rights and states. */
const nulls = (o: Record<string, unknown>, keys: string[]) => {
  for (const k of keys) if (o[k] === "") o[k] = null;
  return o;
};

/** A01 — open a ticket. */
export async function createTicket(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, ["entity_id", "title", "description", "kind", "category_id", "impact", "urgency", "asset_id"]),
    ["category_id", "asset_id"],
  );
  let id: string;
  try {
    id = (await request<{ id: string }>("POST", "/helpdesk/tickets", data)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/helpdesk/tickets/${id}`);
}

const BODY: Record<string, (f: FormData) => Record<string, unknown>> = {
  assign: (f) => nulls({ assignee_id: String(f.get("assignee_id") ?? "") }, ["assignee_id"]),
  start: () => ({}),
  resume: () => ({}),
  wait: (f) => ({ text: String(f.get("text") ?? "") }),
  resolve: (f) => ({ text: String(f.get("text") ?? "") }),
  reopen: (f) => ({ text: String(f.get("text") ?? "") }),
  cancel: (f) => ({ text: String(f.get("text") ?? "") }),
  close: (f) => nulls({ satisfaction: String(f.get("satisfaction") ?? "") }, ["satisfaction"]),
  comments: (f) => ({ body: String(f.get("body") ?? ""), internal: f.get("internal") === "on" }),
};

/** A02–A10 — the `action` field names the endpoint. */
export async function ticketAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id") ?? ""));
  const action = String(form.get("action") ?? "");
  const { t } = await getT();
  if (!(action in BODY)) return { error: t("errors.generic") };
  try {
    await request("POST", `/helpdesk/tickets/${id}/${action}`, BODY[action](form));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("helpdesk.done") };
}

/** A11 — new asset. */
export async function createAsset(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, ["entity_id", "name", "type_id", "serial_number", "hostname", "warranty_until", "location"]),
    ["warranty_until"],
  );
  try {
    await request("POST", "/helpdesk/assets", data);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("helpdesk.done") };
}

/** A12, A13 — assign, return, repair, back from repair, retire. */
export async function assetAction(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id") ?? ""));
  const action = String(form.get("action") ?? "");
  const body: Record<string, Record<string, unknown>> = {
    assign: { user_id: String(form.get("user_id") ?? "") },
    return: {},
    repair: { status: "in_repair", reason: String(form.get("reason") ?? "") },
    back: { status: "in_stock" },
    retire: { reason: String(form.get("reason") ?? "") },
  };
  const path = { assign: "assign", return: "return", repair: "set-status", back: "set-status", retire: "retire" }[
    action
  ];
  const { t } = await getT();
  if (!path) return { error: t("errors.generic") };
  try {
    await request("POST", `/helpdesk/assets/${id}/${path}`, body[action]);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("helpdesk.done") };
}

/** A14 — new licence (the software is created on the fly). */
export async function createLicense(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nulls(
    formObject(form, ["entity_id", "software_name", "publisher", "kind", "seats", "license_key", "expires_on"]),
    ["expires_on"],
  );
  try {
    await request("POST", "/helpdesk/licenses", data);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("helpdesk.done") };
}

/** A15 — give a seat to a person. */
export async function assignSeat(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(String(form.get("id") ?? ""));
  try {
    await request("POST", `/helpdesk/licenses/${id}/seats`, { user_id: String(form.get("user_id") ?? "") });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("helpdesk.done") };
}

/* ---- configuration (admin) ---- */
async function admin(call: () => Promise<unknown>): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("helpdesk.config.saved") };
}

const CONFIG_KINDS = ["categories", "asset-types"];

export async function addConfigValue(_p: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind"));
  if (!CONFIG_KINDS.includes(kind)) return { error: "?" };
  return admin(() =>
    request(
      "POST",
      `/helpdesk/config/${kind}`,
      formObject(form, ["entity_id", "code", "label", "team_id", "prefix", "is_workstation"]),
    ),
  );
}

export async function toggleConfigValue(_p: FormState, form: FormData): Promise<FormState> {
  const kind = String(form.get("kind"));
  if (!CONFIG_KINDS.includes(kind)) return { error: "?" };
  return admin(() =>
    request("POST", `/helpdesk/config/${kind}/${encodeURIComponent(String(form.get("id")))}/toggle`, {}),
  );
}

export async function setCategoryTeam(_p: FormState, form: FormData): Promise<FormState> {
  return admin(() =>
    request(
      "POST",
      `/helpdesk/config/categories/${encodeURIComponent(String(form.get("id")))}/team`,
      formObject(form, ["team_id"]),
    ),
  );
}

export async function saveSla(_p: FormState, form: FormData): Promise<FormState> {
  return admin(() =>
    request(
      "POST",
      "/helpdesk/config/sla",
      formObject(form, ["entity_id", "category_id", "priority", "response_hours", "resolution_hours"]),
    ),
  );
}

export async function deleteSla(_p: FormState, form: FormData): Promise<FormState> {
  return admin(() => request("DELETE", `/helpdesk/config/sla/${encodeURIComponent(String(form.get("id")))}`));
}

/** A15 — take a seat back (the person left, the computer was retired). */
export async function releaseSeat(_p: FormState, form: FormData): Promise<FormState> {
  const lic = encodeURIComponent(String(form.get("license_id")));
  const seat = encodeURIComponent(String(form.get("id")));
  return admin(() => request("POST", `/helpdesk/licenses/${lic}/seats/${seat}/release`, {}));
}
