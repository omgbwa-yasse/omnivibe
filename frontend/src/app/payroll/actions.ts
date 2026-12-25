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
  return { ok: done ? await done(out) : (await getT()).t("payroll.saved") };
}

/** F09 — open the month (RG08: one open period). */
export async function openPeriod(_p: FormState, form: FormData): Promise<FormState> {
  const [year, month] = s(form, "month").split("-");
  let created: { id: string };
  try {
    created = await request("POST", "/payroll/periods", { entity_id: s(form, "entity_id"), year, month });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/payroll/period?id=${created.id}`);
}

const PERIOD_ACTIONS = ["calculate", "validate", "unvalidate", "close", "distribute"];

/** F10, F13, F16 — calculate, validate (SoD1), close, distribute. */
export async function periodAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!PERIOD_ACTIONS.includes(action)) return { error: "?" };
  const { t } = await getT();
  return run(
    () => request("POST", `/payroll/periods/${id(form)}/${action}`, {}),
    (out) => {
      if (action === "calculate") {
        const o = out as { payslips: number; excluded: number; blocking: number };
        return t("payroll.calculated", { payslips: o.payslips, excluded: o.excluded, blocking: o.blocking });
      }
      if (action === "distribute") return t("payroll.distributed", { n: (out as { distributed: number }).distributed });
      return t("payroll.saved");
    },
  );
}

/** F10 — simulation for one employee, optional exceptional bonus; nothing is written. */
export async function simulate(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const bonus = s(form, "bonus");
  let out: {
    gross: string;
    deductions: string;
    net: string;
    employer_charges: string;
    anomalies: { message: string }[];
  };
  try {
    out = await request("POST", `/payroll/periods/${id(form)}/simulate`, {
      employee_id: s(form, "employee_id"),
      inputs: bonus ? { PRIME: { amount: bonus } } : {},
    });
  } catch (err) {
    return toFormState(err);
  }
  const fmt = (v: string) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(Number(v));
  const head = t("payroll.simulation", {
    gross: fmt(out.gross),
    deductions: fmt(out.deductions),
    net: fmt(out.net),
    employer: fmt(out.employer_charges),
  });
  return { ok: out.anomalies.length ? `${head} — ${out.anomalies.map((a) => a.message).join(" · ")}` : head };
}

/** F07 — variable element of the period. */
export async function addVariable(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/payroll/periods/${id(form, "period_id")}/variables`, {
      employee_id: s(form, "employee_id"),
      item_id: s(form, "item_id"),
      quantity: opt(s(form, "quantity")),
      rate: opt(s(form, "rate")),
      amount: opt(s(form, "amount")),
      note: s(form, "note"),
    }),
  );
}

export async function deleteVariable(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("DELETE", `/payroll/variables/${id(form)}`));
}

/** S11 — CSV import of the variables, simulation first. */
export async function importVariables(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: t("payroll.chooseFile") };
  const out = new FormData();
  out.append("dry_run", form.get("dry_run") === "on" ? "true" : "false");
  out.append("file", file, file.name);
  let res: { dry_run: boolean; valid: number; created: number; errors: { line: number; error: string }[] };
  try {
    res = await upload(`/payroll/periods/${id(form, "period_id")}/import`, out);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const head = t(res.dry_run ? "payroll.importSimulated" : "payroll.imported", {
    valid: res.valid,
    created: res.created,
    errors: res.errors.length,
  });
  const errors = res.errors.map((e) => `L${e.line} : ${e.error}`).join(" · ");
  return res.errors.length ? { error: `${head} — ${errors}` } : { ok: head };
}

/** F12 — acknowledge a non-blocking anomaly. */
export async function acknowledge(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/payroll/anomalies/${id(form)}/acknowledge`, { note: s(form, "note") }));
}

/** F14 — recall on a closed period. */
export async function createRecall(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/payroll/recalls", {
      entity_id: s(form, "entity_id"),
      employee_id: s(form, "employee_id"),
      origin_id: s(form, "origin_id"),
      reason: s(form, "reason"),
      changes: [
        {
          item_code: s(form, "item_code"),
          quantity: opt(s(form, "quantity")),
          amount: opt(s(form, "amount")),
        },
      ],
    }),
  );
}

/** F18 — mark a declaration as filed. */
export async function fileDeclaration(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/payroll/declarations/${id(form)}`, {}));
}

// ── Configuration (F01–F06, F20) ────────────────────────────────────────────────────────────
export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/payroll/config/defaults?entity=${s(form, "entity_id")}`, { entity_id: s(form, "entity_id") }),
    (out) => {
      const counts = Object.entries(out as Record<string, number>).map(([k, v]) => `${k} : ${v}`);
      return counts.length ? `${t("payroll.installed")} — ${counts.join(", ")}` : t("payroll.nothingToInstall");
    },
  );
}

export async function saveRegistration(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("PATCH", `/payroll/config/registration?entity=${s(form, "entity_id")}`, {
      entity_id: s(form, "entity_id"),
      social_number: s(form, "social_number"),
      tax_id: s(form, "tax_id"),
      family_regime: s(form, "family_regime"),
      risk_class: s(form, "risk_class"),
    }),
  );
}

export async function confirmValue(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/payroll/config/confirm?entity=${s(form, "entity_id")}`, {
      entity_id: s(form, "entity_id"),
      kind: s(form, "kind"),
      id: s(form, "id"),
    }),
  );
}

export async function addConstantValue(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/payroll/constants/${id(form)}/values`, {
      value: s(form, "value"),
      valid_from: s(form, "valid_from"),
      source: s(form, "source"),
    }),
  );
}

export async function toggleItem(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("PATCH", `/payroll/items/${id(form)}`, { is_active: s(form, "active") === "true" }));
}

export async function createItem(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", "/payroll/items", {
      entity_id: s(form, "entity_id"),
      code: s(form, "code"),
      name: s(form, "name"),
      kind: s(form, "kind"),
      order: s(form, "order"),
      amount: s(form, "amount"),
      base: s(form, "base"),
      rate: s(form, "rate"),
      employer_rate: s(form, "employer_rate"),
      bases: form.getAll("bases").map(String),
      valid_from: opt(s(form, "valid_from")),
    }),
  );
}

export async function addItemVersion(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/payroll/items/${id(form)}/versions`, {
      valid_from: s(form, "valid_from"),
      amount: s(form, "amount"),
      base: s(form, "base"),
      rate: s(form, "rate"),
      employer_rate: s(form, "employer_rate"),
      bases: form.getAll("bases").map(String),
      source: s(form, "source"),
    }),
  );
}

/** F06 — payroll file of an employee: profile and fixed elements. */
export async function saveEmployeeFile(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/payroll/employees/${id(form, "employee_id")}`, {
      profile_id: opt(s(form, "profile_id")),
      item_id: opt(s(form, "item_id")),
      amount: opt(s(form, "amount")),
      valid_from: opt(s(form, "valid_from")),
    }),
  );
}
