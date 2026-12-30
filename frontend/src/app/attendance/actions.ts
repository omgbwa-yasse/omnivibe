"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request, upload } from "@/lib/api";

const s = (form: FormData, k: string) => String(form.get(k) ?? "").trim();
const id = (form: FormData) => encodeURIComponent(s(form, "id"));

async function run(call: () => Promise<unknown>): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("attendance.saved") };
}

/** F01 — self punch (direction alternates when empty). */
export async function punchMe(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/attendance/me/punch?entity=${s(form, "entity_id")}`, {
      entity_id: s(form, "entity_id"),
      direction: s(form, "direction"),
    }),
  );
}

/** F09 — leave request (for oneself). */
export async function requestLeave(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/attendance/requests", {
      entity_id: s(form, "entity_id"),
      absence_type_id: s(form, "absence_type_id"),
      starts_on: s(form, "starts_on"),
      ends_on: s(form, "ends_on") || s(form, "starts_on"),
      start_afternoon: form.get("start_afternoon") === "on",
      end_morning: form.get("end_morning") === "on",
      reason: s(form, "reason"),
      submit: true,
    }),
  );
}

const REQUEST_ACTIONS = ["submit", "approve", "reject", "cancel", "shorten"];

/** F10–F12 — transitions of a request (rights and SoD checked by the API). */
export async function requestAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!REQUEST_ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request("POST", `/attendance/requests/${id(form)}/${action}`, {
      note: s(form, "note"),
      reason: s(form, "note"),
      ends_on: s(form, "ends_on") || undefined,
    }),
  );
}

/** F05 — settle an anomaly. */
export async function settleAnomaly(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/attendance/anomalies/${id(form)}/settle`, {
      action: s(form, "action"),
      reason: s(form, "reason"),
    }),
  );
}

/** F06 — overtime decision. */
export async function decideOvertime(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/attendance/overtime/${id(form)}/decide`, {
      decision: s(form, "decision"),
      note: s(form, "note"),
    }),
  );
}

/** F08 — approve a balance adjustment (SoD3). */
export async function approveAdjustment(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/attendance/adjustments/${id(form)}/approve`, {}));
}

/** F16–F18 — timesheet validation, period closing and reopening. */
export async function periodAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (action === "validate") return run(() => request("POST", `/attendance/timesheets/${id(form)}/validate`, {}));
  if (!["close", "reopen"].includes(action)) return { error: "?" };
  return run(() =>
    request("POST", `/attendance/periods/${id(form)}/${action}`, {
      force_reason: s(form, "reason"),
      reason: s(form, "reason"),
    }),
  );
}

/** F02 / F03 / F21 — configuration. */
export async function addHoliday(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/attendance/holidays", {
      entity_id: s(form, "entity_id"),
      date: s(form, "date"),
      name: s(form, "name"),
      paid: form.get("paid") === "on",
      half_day: form.get("half_day") === "on",
    }),
  );
}

export async function deleteHoliday(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/attendance/holidays/${id(form)}`));
}

export async function generateHolidays(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/attendance/holidays/generate", { entity_id: s(form, "entity_id"), year: s(form, "year") }),
  );
}

export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", "/attendance/config/defaults", { entity_id: s(form, "entity_id") }));
}

const REF_KINDS = ["absence-types", "accrual-rules", "overtime-rules"];

export async function toggleReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = s(form, "kind");
  if (!REF_KINDS.includes(kind)) return { error: "?" };
  return run(() => request("PATCH", `/attendance/${kind}/${id(form)}`, { is_active: s(form, "active") === "true" }));
}

/** F12 — attach a supporting document (content checked by the API). */
export async function attachFile(_p: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: (await getT()).t("attendance.chooseFile") };
  const out = new FormData();
  out.append("file", file, file.name);
  return run(() => upload(`/attendance/requests/${id(form)}/attach`, out));
}

/** F13 — hand one's approvals to someone for a period. */
export async function delegateApprovals(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/attendance/delegations?entity=${s(form, "entity_id")}`, {
      entity_id: s(form, "entity_id"),
      delegate_id: Number(s(form, "delegate_id")),
      starts_on: s(form, "starts_on"),
      ends_on: s(form, "ends_on"),
    }),
  );
}

/** F18 — collective absence for a unit or the whole entity; failures are listed per employee. */
export async function collectiveAbsence(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  let out: { created: number; errors: { employee: string; error: string }[] };
  try {
    out = await request("POST", "/attendance/collective", {
      entity_id: s(form, "entity_id"),
      absence_type_id: s(form, "absence_type_id"),
      unit_ids: s(form, "unit_id") ? [Number(s(form, "unit_id"))] : undefined,
      starts_on: s(form, "starts_on"),
      ends_on: s(form, "ends_on") || s(form, "starts_on"),
      reason: s(form, "reason"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const errors = out.errors.map((e) => `${e.employee} : ${e.error}`).join(" · ");
  return { ok: `${t("attendance.created", { n: out.created })}${errors ? ` — ${errors}` : ""}` };
}

/** F20 — CSV imports (punches or opening balances), simulated first when asked. */
export async function importFile(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: t("attendance.chooseFile") };
  const out = new FormData();
  out.append("entity_id", s(form, "entity_id"));
  out.append("dry_run", form.get("dry_run") === "on" ? "true" : "false");
  out.append("file", file, file.name);
  let res: {
    dry_run: boolean;
    created: number;
    ignored?: number;
    pending?: number;
    errors: { line: number; error: string }[];
  };
  try {
    const kind = s(form, "kind") === "balances" ? "balances" : "punches";
    res = await upload(`/attendance/import/${kind}`, out);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const errors = res.errors.map((e) => `L${e.line} : ${e.error}`).join(" · ");
  const head = t(res.dry_run ? "attendance.importSimulated" : "attendance.imported", {
    created: res.created,
    ignored: res.ignored ?? res.pending ?? 0,
    errors: res.errors.length,
  });
  return res.errors.length ? { error: `${head} — ${errors}` } : { ok: head };
}

/** F01 — create a schedule: fixed (one week), cyclic (days ticked per week of the cycle) or flexible
 * (weekly volume, no slots). */
export async function createSchedule(_p: FormState, form: FormData): Promise<FormState> {
  const kind = ["fixed", "cyclic", "flexible"].includes(s(form, "kind")) ? s(form, "kind") : "fixed";
  const weeks = kind === "cyclic" ? Math.min(4, Math.max(2, Number(s(form, "cycle_weeks") || 2))) : 1;
  const slots =
    kind === "flexible"
      ? []
      : Array.from({ length: weeks }, (_, week) =>
          form.getAll(`weekday_${week}`).map((d) => ({
            week,
            weekday: Number(d),
            starts_at: s(form, "starts_at"),
            ends_at: s(form, "ends_at"),
            break_minutes: Number(s(form, "break_minutes") || 0),
          })),
        ).flat();
  return run(() =>
    request("POST", "/attendance/schedules", {
      entity_id: s(form, "entity_id"),
      code: s(form, "code"),
      name: s(form, "name"),
      kind,
      cycle_weeks: weeks,
      cycle_start: kind === "cyclic" ? s(form, "cycle_start") || null : null,
      flexible_weekly_minutes: kind === "flexible" ? Math.round(Number(s(form, "weekly_hours") || 0) * 60) : null,
      is_default: form.get("is_default") === "on",
      slots,
    }),
  );
}

/** F06 — new absence type (its behaviour is locked once used: RG06). */
export async function createAbsenceType(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/attendance/absence-types", {
      entity_id: s(form, "entity_id"),
      code: s(form, "code"),
      name: s(form, "name"),
      unit: s(form, "unit") || "day",
      paid: form.get("paid") === "on",
      deducts_balance: form.get("deducts_balance") === "on",
      requires_attachment: form.get("requires_attachment") === "on",
      confidential: form.get("confidential") === "on",
      color: s(form, "color") || "#2563eb",
    }),
  );
}

/** F25 — attendance sheet: only the times that changed are written by the API. */
export async function saveSheet(_p: FormState, form: FormData): Promise<FormState> {
  const rows = form.getAll("employee").map((e) => ({
    employee_id: String(e),
    in: s(form, `in_${e}`),
    out: s(form, `out_${e}`),
  }));
  return run(() =>
    request("POST", `/attendance/sheet?entity=${encodeURIComponent(s(form, "entity_id"))}`, {
      date: s(form, "date"),
      note: s(form, "note"),
      rows,
    }),
  );
}
