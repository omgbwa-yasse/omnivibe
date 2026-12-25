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
  return { ok: done ? await done(out) : (await getT()).t("training.saved") };
}

// ── Needs, requests, development (F11, F20) ────────────────────────────────────────────────
export async function requestNeed(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/needs", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      course_id: opt(s(form, "course_id")),
      skill_id: opt(s(form, "skill_id")),
      target_level: opt(s(form, "target_level")),
      reason: s(form, "reason"),
    }),
  );
}

export async function decideNeed(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/training/needs/${id(form)}/decide`, {
      approve: s(form, "approve") === "1",
      note: s(form, "note"),
    }),
  );
}

export async function createDevPlan(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/development", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      title: s(form, "title"),
      ends_on: opt(s(form, "ends_on")),
    }),
  );
}

export async function addDevAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/training/development/${id(form)}/actions`, {
      kind: s(form, "kind"),
      label: s(form, "label"),
      course_id: opt(s(form, "course_id")),
      due_on: opt(s(form, "due_on")),
    }),
  );
}

export async function setDevAction(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/training/development/actions/${id(form)}`, { status: s(form, "status") }));
}

// ── Evaluations (F17, F18) ─────────────────────────────────────────────────────────────────
export async function submitEvaluation(_p: FormState, form: FormData): Promise<FormState> {
  const answers: Record<string, string> = {};
  for (const [k, v] of form.entries()) if (k.startsWith("q_")) answers[k.slice(2)] = String(v);
  try {
    await request("POST", `/training/evaluations/${id(form)}`, { answers });
  } catch (err) {
    return toFormState(err);
  }
  redirect("/training");
}

// ── Catalogue (F06, F07) ───────────────────────────────────────────────────────────────────
export async function saveCourse(_p: FormState, form: FormData): Promise<FormState> {
  const skill = s(form, "skill_id");
  const body = {
    entity_id: s(form, "entity_id"),
    code: s(form, "code"),
    name: s(form, "name"),
    category_id: s(form, "category_id"),
    provider_id: s(form, "provider_id"),
    qualification_type_id: s(form, "qualification_type_id"),
    modality: s(form, "modality") || "onsite",
    internal: on(form, "internal"),
    visible: on(form, "visible"),
    hours: s(form, "hours") || "7",
    cost_per_participant: s(form, "cost_per_participant") || "0",
    attendance_threshold: s(form, "attendance_threshold"),
    pass_mark: s(form, "pass_mark"),
    objectives: s(form, "objectives"),
    prerequisites: s(form, "prerequisites"),
    skills: skill ? [{ skill_id: skill, level: s(form, "skill_level") }] : [],
  };
  const pk = s(form, "id");
  return run(() =>
    pk
      ? request("PATCH", `/training/courses/${encodeURIComponent(pk)}`, body)
      : request("POST", "/training/courses", body),
  );
}

export async function toggleCourse(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("PATCH", `/training/courses/${id(form)}`, { is_active: s(form, "active") === "1" }));
}

export async function addProvider(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/providers", {
      entity_id: s(form, "entity_id"),
      code: s(form, "code"),
      name: s(form, "name"),
      contact: s(form, "contact"),
      accreditation_number: s(form, "accreditation_number"),
      accreditation_until: opt(s(form, "accreditation_until")),
    }),
  );
}

export async function addTrainer(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/trainers", {
      entity_id: s(form, "entity_id"),
      employee_id: opt(s(form, "employee_id")),
      name: s(form, "name"),
      provider_id: opt(s(form, "provider_id")),
    }),
  );
}

// ── Sessions (F13–F16) ─────────────────────────────────────────────────────────────────────
export async function createSession(_p: FormState, form: FormData): Promise<FormState> {
  let created: { id: string };
  try {
    created = await request("POST", "/training/sessions", {
      entity_id: s(form, "entity_id"),
      course_id: s(form, "course_id"),
      starts_on: s(form, "starts_on"),
      ends_on: s(form, "ends_on") || s(form, "starts_on"),
      place: s(form, "place"),
      capacity_min: s(form, "capacity_min") || "0",
      capacity_max: s(form, "capacity_max") || "12",
      plan_line_id: opt(s(form, "plan_line_id")),
      trainer_ids: all(form, "trainer_ids"),
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/training/sessions?id=${created.id}`);
}

const SESSION_ACTIONS = ["open", "confirm", "held", "cancel", "close"];

export async function sessionAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!SESSION_ACTIONS.includes(action)) return { error: "?" };
  const { t } = await getT();
  return run(
    () => request("POST", `/training/sessions/${id(form)}/${action}`, { reason: s(form, "reason") }),
    (out) => {
      const o = out as Record<string, number>;
      return action === "close"
        ? t("training.closed", { passed: o.passed, failed: o.failed, no_show: o.no_show })
        : t("training.saved");
    },
  );
}

export async function enroll(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/training/sessions/${id(form)}/enroll`, {
        employee_ids: all(form, "employee_ids"),
        need_id: opt(s(form, "need_id")),
      }),
    (out) => {
      const w = (out as { warnings: Record<string, string[]> }).warnings;
      const list = Object.entries(w).map(([n, ws]) => `${n} : ${ws.join(" ")}`);
      return list.length ? `${t("training.saved")} ${list.join(" · ")}` : t("training.saved");
    },
  );
}

export async function selfEnroll(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/training/sessions/${id(form)}/enroll`, { employee_id: s(form, "employee_id") }));
}

export async function saveAttendance(_p: FormState, form: FormData): Promise<FormState> {
  const rows: { enrollment_id: string; slot_id: string; status: string }[] = [];
  for (const [k, v] of form.entries()) {
    if (!k.startsWith("a_") || !v) continue;
    const [, enrollment_id, slot_id] = k.split("_");
    rows.push({ enrollment_id, slot_id, status: String(v) });
  }
  return run(() => request("POST", `/training/sessions/${id(form)}/attendance`, { rows }));
}

export async function enrollmentAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!["withdraw", "score"].includes(action)) return { error: "?" };
  return run(() =>
    request("POST", `/training/enrollments/${id(form)}/${action}`, {
      reason: s(form, "reason"),
      score: s(form, "score"),
    }),
  );
}

export async function addCost(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/training/sessions/${id(form)}/costs`, {
      nature: s(form, "nature"),
      planned: s(form, "planned") || "0",
      actual: s(form, "actual") || "0",
      funder: s(form, "funder"),
      funded: s(form, "funded") || "0",
    }),
  );
}

// ── Plan (F12) ─────────────────────────────────────────────────────────────────────────────
export async function createPlan(_p: FormState, form: FormData): Promise<FormState> {
  let created: { id: string };
  try {
    created = await request("POST", "/training/plans", {
      entity_id: s(form, "entity_id"),
      year: s(form, "year"),
      budget: s(form, "budget") || "0",
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/training/plan?id=${created.id}`);
}

export async function addPlanLine(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/training/plans/${id(form)}/lines`, {
      course_id: s(form, "course_id"),
      seats: s(form, "seats") || "1",
      budget: s(form, "budget") || "0",
      need_ids: all(form, "need_ids"),
    }),
  );
}

export async function planAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!["approve", "close", "copy"].includes(action)) return { error: "?" };
  return run(() => request("POST", `/training/plans/${id(form)}/${action}`, {}));
}

// ── Skills (F01–F05) ───────────────────────────────────────────────────────────────────────
export async function createSkill(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/skills", {
      entity_id: s(form, "entity_id"),
      code: s(form, "code"),
      name: s(form, "name"),
      family_id: s(form, "family_id"),
      external_uri: s(form, "external_uri"),
    }),
  );
}

export async function setRequirement(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/jobs", {
      entity_id: s(form, "entity_id"),
      job_id: s(form, "job_id"),
      skill_id: s(form, "skill_id"),
      level: opt(s(form, "level")) ?? null,
      critical: on(form, "critical"),
    }),
  );
}

export async function assess(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/assessments", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      skill_id: s(form, "skill_id"),
      level: s(form, "level"),
      comment: s(form, "comment"),
    }),
  );
}

export async function decideAssessment(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/training/assessments/${id(form)}/decide`, {
      approve: s(form, "approve") === "1",
      level: opt(s(form, "level")),
    }),
  );
}

export async function needsFromGaps(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", "/training/skills/needs-from-gaps", {
        entity_id: s(form, "entity_id"),
        critical_only: on(form, "critical_only"),
      }),
    (out) => t("training.needsCreated", { n: (out as { created: number }).created }),
  );
}

async function importFile(path: string, form: FormData): Promise<FormState> {
  const file = form.get("file");
  const { t } = await getT();
  if (!(file instanceof File) || file.size === 0) return { error: t("training.chooseFile") };
  const body = new FormData();
  body.set("entity_id", s(form, "entity_id"));
  body.set("dry_run", on(form, "dry_run") ? "1" : "0");
  body.set("file", file);
  return run(
    () => upload(path, body),
    (out) => {
      const o = out as { valid: number; created: number; errors: { line: number; error: string }[] };
      const errors = o.errors.map((e) => `L${e.line} ${e.error}`).join(" · ");
      return `${t("training.imported", { valid: o.valid, created: o.created, errors: o.errors.length })}${errors ? ` — ${errors}` : ""}`;
    },
  );
}

export async function importSkills(_p: FormState, form: FormData): Promise<FormState> {
  return importFile("/training/skills/import", form);
}

export async function importHistory(_p: FormState, form: FormData): Promise<FormState> {
  return importFile("/training/history", form);
}

// ── Qualifications (F08) ───────────────────────────────────────────────────────────────────
export async function grantQualification(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/training/qualifications", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      qtype_id: s(form, "qtype_id"),
      obtained_on: s(form, "obtained_on"),
      proof: s(form, "proof"),
    }),
  );
}

export async function revokeQualification(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/training/qualifications/${id(form)}/revoke`, { reason: s(form, "reason") }));
}

export async function saveQType(_p: FormState, form: FormData): Promise<FormState> {
  const pk = s(form, "id");
  const body = {
    entity_id: s(form, "entity_id"),
    ...(pk ? {} : { code: s(form, "code"), name: s(form, "name") }),
    validity_months: s(form, "validity_months"),
    notice_days: s(form, "notice_days"),
    recycling_course_id: s(form, "recycling_course_id"),
    blocking: on(form, "blocking"),
    is_active: on(form, "is_active"),
    confirm: on(form, "confirm"),
    ...(pk ? { job_ids: all(form, "job_ids") } : {}),
  };
  return run(() =>
    pk
      ? request("PATCH", `/training/qualification-types/${encodeURIComponent(pk)}`, body)
      : request("POST", "/training/qualification-types", body),
  );
}

// ── Configuration ──────────────────────────────────────────────────────────────────────────
export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () => request("POST", "/training/config/defaults", { entity_id: s(form, "entity_id") }),
    (out) => {
      const o = out as Record<string, number>;
      const parts = Object.entries(o).map(([k, v]) => `${k} ${v}`);
      return parts.length ? `${t("training.installed")} : ${parts.join(", ")}` : t("training.nothingToInstall");
    },
  );
}

export async function saveSetting(_p: FormState, form: FormData): Promise<FormState> {
  const type = s(form, "type");
  const raw = s(form, "value");
  const value = type === "boolean" ? on(form, "value") : type === "integer" ? Number(raw) : raw;
  return run(() =>
    request("PATCH", `/training/config?entity=${encodeURIComponent(s(form, "entity_id"))}`, {
      key: s(form, "key"),
      value,
    }),
  );
}
