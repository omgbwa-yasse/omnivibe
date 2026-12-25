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
const on = (form: FormData, k: string) => form.get(k) === "on" || form.get(k) === "true";
const all = (form: FormData, k: string) => form.getAll(k).map(String).filter(Boolean);
const pick = (form: FormData, keys: string[]) => Object.fromEntries(keys.map((k) => [k, s(form, k)]));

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
  return { ok: done ? await done(out) : (await getT()).t("recruitment.saved") };
}

// ── Requisitions (F01) ─────────────────────────────────────────────────────────────────────
export async function saveRequisition(_p: FormState, form: FormData): Promise<FormState> {
  const body = {
    ...pick(form, ["job_id", "unit_id", "reason_id", "contract_kind", "justification", "headcount", "salary"]),
    wanted_on: opt(s(form, "wanted_on")),
    out_of_plan: on(form, "out_of_plan"),
  };
  return run(() =>
    s(form, "id")
      ? request("PATCH", `/recruitment/requisitions/${id(form)}`, body)
      : request("POST", "/recruitment/requisitions", { ...body, entity_id: s(form, "entity_id") }),
  );
}

export async function requisitionAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/requisitions/${id(form)}/${id(form, "action")}`, { note: s(form, "note") }),
  );
}

// ── Openings (F02–F04) ─────────────────────────────────────────────────────────────────────
export async function createOpening(_p: FormState, form: FormData): Promise<FormState> {
  let created: { id: string } | null = null;
  const state = await run(async () => {
    created = await request<{ id: string }>("POST", "/recruitment/openings", {
      entity_id: s(form, "entity_id"),
      template_id: s(form, "template_id"),
      requisition_id: opt(s(form, "requisition_id")),
      ...(s(form, "requisition_id") ? {} : pick(form, ["title", "job_id", "unit_id"])),
      scorecard_id: opt(s(form, "scorecard_id")),
      deadline: opt(s(form, "deadline")),
      location: s(form, "location"),
      internal: on(form, "internal"),
      panel: all(form, "panel"),
    });
  });
  if (created) redirect(`/recruitment/openings/${(created as { id: string }).id}`);
  return state;
}

export async function updateOpening(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("PATCH", `/recruitment/openings/${id(form)}`, {
      ...pick(form, ["title", "location", "description", "profile", "salary_shown", "headcount"]),
      deadline: opt(s(form, "deadline")),
      internal: on(form, "internal"),
      scorecard_id: opt(s(form, "scorecard_id")),
      panel: all(form, "panel"),
    }),
  );
}

export async function openingAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/recruitment/openings/${id(form)}/${id(form, "action")}`, {}));
}

export async function addApplication(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/openings/${id(form)}/applications`, {
      ...pick(form, ["last_name", "first_names", "email", "phone", "city", "confirm_not_duplicate"]),
      candidate_id: opt(s(form, "candidate_id")),
      source_id: opt(s(form, "source_id")),
    }),
  );
}

export async function importApplications(_p: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  const { t } = await getT();
  if (!(file instanceof File) || file.size === 0) return { error: t("recruitment.chooseFile") };
  const body = new FormData();
  body.set("confirm", on(form, "confirm") ? "1" : "0");
  body.set("file", file);
  return run(
    () => upload(`/recruitment/openings/${id(form)}/import`, body),
    (out) => {
      const o = out as {
        rows: number;
        created: number;
        linked: number;
        done?: boolean;
        errors: { line: number; error: string }[];
      };
      const errors = o.errors.map((e) => `L${e.line} ${e.error}`).join(" · ");
      const msg = t(o.done ? "recruitment.imported" : "recruitment.simulated", {
        rows: o.rows,
        created: o.created,
        linked: o.linked,
        errors: o.errors.length,
      });
      return `${msg}${errors ? ` — ${errors}` : ""}`;
    },
  );
}

export async function bulkApplications(_p: FormState, form: FormData): Promise<FormState> {
  return run(
    () =>
      request("POST", "/recruitment/applications/bulk", {
        entity_id: s(form, "entity_id"),
        ids: all(form, "ids"),
        action: s(form, "action"),
        stage_id: opt(s(form, "stage_id")),
        reason_id: opt(s(form, "reason_id")),
        template_id: opt(s(form, "template_id")),
      }),
    async (out) => (await getT()).t("recruitment.bulkDone", { n: (out as { done: number }).done }),
  );
}

export async function applyInternal(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/recruitment/openings/${id(form)}/apply-internal`, {}));
}

export async function refer(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request(
      "POST",
      `/recruitment/openings/${id(form)}/refer`,
      pick(form, ["last_name", "first_names", "email", "phone", "note"]),
    ),
  );
}

// ── Applications (F07–F15) ─────────────────────────────────────────────────────────────────
export async function applicationAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  const body: Record<string, unknown> = pick(form, [
    "stage_id",
    "reason_id",
    "template_id",
    "comment",
    "opening_id",
    "text",
    "pool_id",
    "starts_at",
    "minutes",
    "mode",
    "place",
    "salary",
    "start_on",
    "ends_on",
    "respond_by",
    "contract_type_code",
    "probation_months",
    "benefits",
    "recommendation",
    "interview_id",
  ]);
  for (const k of Object.keys(body)) if (body[k] === "") delete body[k];
  if (action === "interview") body.panel = all(form, "panel");
  if (action === "evaluate") {
    const scores: Record<string, string> = {};
    for (const [k, v] of form.entries()) if (k.startsWith("score_") && v) scores[k.slice(6)] = String(v);
    body.scores = scores;
    body.submit = s(form, "submit") === "1";
  }
  return run(
    () => request("POST", `/recruitment/applications/${id(form)}/${encodeURIComponent(action)}`, body),
    async (out) => {
      const busy = (out as { busy?: number[] })?.busy ?? [];
      const { t } = await getT();
      return busy.length ? t("recruitment.panelBusy", { n: busy.length }) : t("recruitment.saved");
    },
  );
}

export async function interviewAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/interviews/${id(form)}/${id(form, "action")}`, { report: s(form, "report") }),
  );
}

export async function offerAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/offers/${id(form)}/${id(form, "action")}`, {
      note: s(form, "note"),
      template_id: opt(s(form, "template_id")),
    }),
  );
}

export async function hire(_p: FormState, form: FormData): Promise<FormState> {
  return run(
    () =>
      request("POST", `/recruitment/offers/${id(form)}/hire`, {
        ...pick(form, [
          "sex",
          "birth_date",
          "nationality",
          "employee_type_id",
          "weekly_hours",
          "contract_type",
          "confirm_not_duplicate",
        ]),
        probation_end: opt(s(form, "probation_end")),
      }),
    async (out) => {
      const o = out as { employee_number?: string; contract_number?: string; internal?: boolean };
      const { t } = await getT();
      return o.internal
        ? t("recruitment.hiredInternal")
        : t("recruitment.hiredDone", { e: o.employee_number ?? "", c: o.contract_number ?? "" });
    },
  );
}

// ── Candidates (F05, F06, F16, F17, F21) ───────────────────────────────────────────────────
export async function saveCandidate(_p: FormState, form: FormData): Promise<FormState> {
  const body = pick(form, ["last_name", "first_names", "email", "phone", "city", "notes", "confirm_not_duplicate"]);
  return run(() =>
    s(form, "id")
      ? request("PATCH", `/recruitment/candidates/${id(form)}`, body)
      : request("POST", "/recruitment/candidates", { ...body, entity_id: s(form, "entity_id") }),
  );
}

export async function uploadDocument(_p: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  const { t } = await getT();
  if (!(file instanceof File) || file.size === 0) return { error: t("recruitment.chooseFile") };
  const body = new FormData();
  body.set("kind", s(form, "kind") || "cv");
  body.set("file", file);
  return run(() => upload(`/recruitment/candidates/${id(form)}/documents`, body));
}

export async function addConsent(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/candidates/${id(form)}/consents`, pick(form, ["scope", "origin", "text"])),
  );
}

export async function addToPool(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/recruitment/candidates/${id(form)}/pool`, pick(form, ["pool_id", "note"])));
}

export async function sendMessage(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/recruitment/candidates/${id(form)}/messages`, {
      template_id: opt(s(form, "template_id")),
      application_id: opt(s(form, "application_id")),
      subject: s(form, "subject"),
      body: s(form, "body"),
    }),
  );
}

export async function markSent(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/recruitment/messages/${id(form)}/sent`, {}));
}

// ── Configuration (F20, § 3) ───────────────────────────────────────────────────────────────
export async function saveSetting(_p: FormState, form: FormData): Promise<FormState> {
  const type = s(form, "type");
  const value = type === "boolean" ? on(form, "value") : s(form, "value");
  return run(() =>
    request("PATCH", `/recruitment/config?entity=${encodeURIComponent(s(form, "entity_id"))}`, {
      entity_id: s(form, "entity_id"),
      key: s(form, "key"),
      value,
    }),
  );
}

export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  return run(
    () => request("POST", "/recruitment/config/defaults", { entity_id: s(form, "entity_id") }),
    async (out) => {
      const n = Object.values(out as Record<string, number>).reduce((a, b) => a + b, 0);
      return (await getT()).t("recruitment.defaultsInstalled", { n });
    },
  );
}

export async function saveReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = s(form, "kind");
  const body: Record<string, unknown> = {
    entity_id: s(form, "entity_id"),
    id: opt(s(form, "id")),
    ...pick(form, ["code", "name"]),
  };
  for (const k of ["subject", "body", "side", "unit_cost", "description"]) if (form.has(k)) body[k] = s(form, k);
  if (form.has("replacement")) body.replacement = on(form, "replacement");
  if (form.has("is_active_set")) body.is_active = on(form, "is_active");
  if (kind === "scorecards") {
    body.criteria = s(form, "criteria")
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .map((l) => {
        const [label, weight] = l.split(";");
        return { label: label.trim(), weight: Number(weight) || 1 };
      });
  }
  if (kind === "pipelines") {
    body.stages = s(form, "stages")
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean)
      .map((l) => {
        const [name, role] = l.split(";");
        return { name: name.trim(), role: (role ?? "screening").trim() };
      });
  }
  return run(
    () => request("POST", `/recruitment/reference/${encodeURIComponent(kind)}`, body),
    async (out) => {
      const w = (out as { warnings?: string[] }).warnings ?? [];
      const { t } = await getT();
      return w.length ? t("recruitment.criterionWarning", { terms: w.join(", ") }) : t("recruitment.saved");
    },
  );
}
