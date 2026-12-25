"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 38 — server actions; Django checks rights, states and rules. */
const str = (f: FormData, k: string) => String(f.get(k) ?? "").trim();
const opt = (f: FormData, k: string) => str(f, k) || null;

async function done(): Promise<FormState> {
  refresh();
  return { ok: (await getT()).t("quality.done") };
}

async function run(fn: () => Promise<unknown>): Promise<FormState> {
  try {
    await fn();
  } catch (err) {
    return toFormState(err);
  }
  return done();
}

/** A01 — declare, then open the sheet. */
export async function declareNc(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    id = (
      await request<{ id: string }>("POST", "/quality/nonconformities", {
        entity_id: str(form, "entity_id"),
        title: str(form, "title"),
        description: str(form, "description"),
        source: str(form, "source") || "internal",
        category_id: opt(form, "category_id"),
        process_id: opt(form, "process_id"),
        severity: opt(form, "severity"),
        customer: str(form, "customer"),
        correction: str(form, "correction"),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/quality/nc/${id}`);
}

/** A03 — analysis fields. */
export async function analyseNc(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  return run(() =>
    request("PATCH", `/quality/nonconformities/${id}`, {
      correction: str(form, "correction"),
      disposition: str(form, "disposition"),
      analysis_method: str(form, "analysis_method"),
      causes_5m: form.getAll("causes_5m").map(String),
      root_cause: str(form, "root_cause"),
      ...(form.has("customer_response") ? { customer_response: str(form, "customer_response") } : {}),
    }),
  );
}

/** A02, A08, A09 — `action` names the endpoint. */
export async function ncTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  const action = str(form, "action");
  if (!["start-analysis", "close-minor", "cancel"].includes(action))
    return { error: (await getT()).t("errors.generic") };
  return run(() => request("POST", `/quality/nonconformities/${id}/${action}`, { reason: str(form, "reason") }));
}

/** A04 — action on a non-conformity, or (without `nc`) a preventive / improvement action. */
export async function createAction(_prev: FormState, form: FormData): Promise<FormState> {
  const ncId = str(form, "nc");
  const body = {
    entity_id: str(form, "entity_id") || undefined,
    kind: str(form, "kind") || "corrective",
    title: str(form, "title"),
    description: str(form, "description"),
    owner_id: str(form, "owner_id"),
    due_on: opt(form, "due_on"),
  };
  return run(() =>
    ncId
      ? request("POST", `/quality/nonconformities/${encodeURIComponent(ncId)}/actions`, body)
      : request("POST", "/quality/actions", body),
  );
}

/** A05–A07 and cancel. */
export async function actionStep(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  const step = str(form, "step");
  const body: Record<string, Record<string, unknown>> = {
    start: {},
    complete: { result: str(form, "result") },
    verify: {
      effective: str(form, "effective") === "" ? null : str(form, "effective") === "true",
      comment: str(form, "comment"),
    },
    cancel: { reason: str(form, "reason") },
  };
  if (!(step in body)) return { error: (await getT()).t("errors.generic") };
  return run(() => request("POST", `/quality/actions/${id}/${step}`, body[step]));
}

/** A13 — process, objective, measurement. */
export async function createProcess(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/quality/processes", {
      entity_id: str(form, "entity_id"),
      code: str(form, "code"),
      name: str(form, "name"),
      kind: str(form, "kind"),
      owner_id: opt(form, "owner_id"),
      purpose: str(form, "purpose"),
    }),
  );
}

export async function createObjective(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/quality/processes/${encodeURIComponent(str(form, "process"))}/objectives`, {
      title: str(form, "title"),
      target: str(form, "target"),
      direction: str(form, "direction"),
      frequency: str(form, "frequency"),
      unit_label: str(form, "unit_label"),
    }),
  );
}

export async function recordMeasurement(_prev: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/quality/objectives/${encodeURIComponent(str(form, "objective"))}/measurements`, {
      period_end: str(form, "period_end"),
      value: str(form, "value"),
      comment: str(form, "comment"),
    }),
  );
}

/** A11 — prepare a review, then open it. */
export async function createReview(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    id = (
      await request<{ id: string }>("POST", "/quality/reviews", {
        entity_id: str(form, "entity_id"),
        title: str(form, "title"),
        held_on: str(form, "held_on"),
        period_start: str(form, "period_start"),
        period_end: str(form, "period_end"),
        participants: str(form, "participants"),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/quality/reviews/${id}`);
}

/** A12 — hold the review or add a decision. */
export async function reviewStep(_prev: FormState, form: FormData): Promise<FormState> {
  const id = encodeURIComponent(str(form, "id"));
  if (str(form, "step") === "hold")
    return run(() =>
      request("POST", `/quality/reviews/${id}/hold`, {
        conclusions: str(form, "conclusions"),
        participants: str(form, "participants"),
      }),
    );
  return run(() =>
    request("POST", `/quality/reviews/${id}/decisions`, {
      text: str(form, "text"),
      owner_id: opt(form, "owner_id"),
      due_on: opt(form, "due_on"),
    }),
  );
}
