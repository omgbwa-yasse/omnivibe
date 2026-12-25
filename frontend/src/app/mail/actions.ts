"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { Mail, mailAction, request, upload, type MailRow } from "@/lib/api";

const REGISTER_FIELDS = [
  "entity_id",
  "direction",
  "date",
  "correspondent_id",
  "subject",
  "their_reference",
  "channel",
  "priority",
  "assigned_unit_id",
  "due_on",
  "summary",
];
const ANSWER_FIELDS = ["subject", "date", "channel", "their_reference", "summary"];

const nullIfEmpty = (o: Record<string, unknown>, keys: string[]) => {
  for (const k of keys) if (o[k] === "") o[k] = null;
  return o;
};

/**
 * A01 / A02 — register; A07 — answer (when the form carries `reply_to`).
 * Ids travel in hidden fields: binding them to the action breaks useActionState in Next 16.4.
 */
export async function registerMail(_prev: FormState, form: FormData): Promise<FormState> {
  const replyTo = String(form.get("reply_to") ?? "");
  let id: string;
  try {
    if (replyTo) {
      id = (await mailAction(replyTo, "answer", formObject(form, ANSWER_FIELDS))).id;
    } else {
      const data = nullIfEmpty(
        {
          ...formObject(form, REGISTER_FIELDS),
          confidential: form.get("confidential") === "on",
          has_digital_copy: form.get("has_digital_copy") === "on",
        },
        ["due_on", "assigned_unit_id", "correspondent_id"],
      );
      id = String((await Mail.create(data)).toJSON().id);
    }
  } catch (err) {
    return toFormState(err);
  }
  // Digital copy: each chosen file goes to the mail's attachments (storage space of the correspondence).
  for (const f of form.getAll("files")) {
    if (!(f instanceof File) || !f.size) continue;
    const body = new FormData();
    body.set("file", f);
    try {
      await upload(`/correspondence/mails/${encodeURIComponent(id)}/attachments`, body);
    } catch (err) {
      const state = await toFormState(err);
      return {
        ...state,
        error: `${(await getT()).t("mail.form.fileFailed", { defaultValue: "Courrier enregistré, mais un fichier n'a pas pu être joint" })} : ${state.error ?? f.name}`,
      };
    }
  }
  // Mail type: the mail starts its circuit (office to office, with deadlines) as soon as it is registered.
  const circuit = String(form.get("circuit_id") ?? "");
  if (circuit && !replyTo) {
    try {
      await request("POST", `/correspondence/mails/${encodeURIComponent(id)}/circuit`, { circuit_id: Number(circuit) });
    } catch (err) {
      const state = await toFormState(err);
      return {
        ...state,
        error: `${(await getT()).t("mail.circuit.startFailed", { defaultValue: "Courrier enregistré, mais son circuit n'a pas démarré" })} : ${state.error ?? ""}`,
      };
    }
  }
  redirect(`/mail/${id}?registered=1`);
}

/** Add-on « Routing workflow » — start the circuit of a mail type for an existing mail. */
export async function startCircuit(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  try {
    await request("POST", `/correspondence/mails/${encodeURIComponent(id)}/circuit`, {
      circuit_id: Number(form.get("circuit_id") || 0),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("mail.circuit.started", { defaultValue: "Circuit démarré" }) };
}

/** Add-on « Routing workflow » — create or edit a mail type and its circuit. */
export async function saveCircuit(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const data: Record<string, unknown> = {
    ...formObject(form, ["code", "name", "direction"]),
    workflow_id: Number(form.get("workflow_id") || 0) || null,
    close_mail_when_done: form.get("close_mail_when_done") === "on",
    is_active: form.get("is_active") === "on",
  };
  try {
    if (id) await request("PATCH", `/correspondence/circuits/${encodeURIComponent(id)}`, data);
    else await request("POST", "/correspondence/circuits", { ...data, entity_id: Number(form.get("entity_id")) });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("mail.circuit.saved", { defaultValue: "Type de courrier enregistré" }) };
}

/** A10 — correct a mail. */
export async function updateMail(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const changes = {
    ...formObject(form, ["subject", "correspondent_id", "their_reference", "summary", "priority", "channel"]),
    confidential: form.get("confidential") === "on",
    ...(form.has("has_digital_copy_shown") ? { has_digital_copy: form.get("has_digital_copy") === "on" } : {}),
  };
  try {
    await request<MailRow>("PATCH", `/correspondence/mails/${encodeURIComponent(id)}`, changes);
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/mail/${id}`);
}

const TRANSITIONS = {
  assign: (f: FormData) =>
    nullIfEmpty({ unit_id: String(f.get("unit_id") ?? ""), due_on: String(f.get("due_on") ?? "") }, ["due_on"]),
  "due-date": (f: FormData) => nullIfEmpty({ due_on: String(f.get("due_on") ?? "") }, ["due_on"]),
  start: () => ({}),
  close: () => ({}),
  dismiss: (f: FormData) => ({ reason: String(f.get("reason") ?? "") }),
} as const;

/** A03–A06, A08, A09 — one transition per submit; the button's `action` value names it. */
export async function transition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "") as keyof typeof TRANSITIONS;
  if (!(action in TRANSITIONS)) return { error: (await getT()).t("errors.generic") };
  try {
    await mailAction(id, action, TRANSITIONS[action](form));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("mail.actions.done") };
}
