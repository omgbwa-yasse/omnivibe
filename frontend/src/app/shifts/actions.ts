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

async function run(call: () => Promise<unknown>, done?: (out: unknown) => string | undefined): Promise<FormState> {
  let out: unknown;
  try {
    out = await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const { t } = await getT();
  return { ok: done?.(out) ?? t("shifts.saved") };
}

type Refused = { refused?: { employee: string; date: string; error: string }[] };
const refusedText = (out: unknown) =>
  ((out as Refused).refused ?? []).map((r) => `${r.employee} ${r.date} : ${r.error}`).join(" · ");

/** F05 — create a roster for a unit and a period, then open it. */
export async function createRoster(_p: FormState, form: FormData): Promise<FormState> {
  let created: { id: string };
  try {
    created = await request("POST", "/shifts/rosters", {
      entity_id: s(form, "entity_id"),
      unit_id: s(form, "unit_id"),
      starts_on: s(form, "starts_on"),
      ends_on: s(form, "ends_on"),
      name: s(form, "name"),
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/shifts/planning?roster=${created.id}`);
}

/** F06 — add a shift (from a shift type, or free hours). Warnings (RG, P10 = warn) are shown. */
export async function addShift(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/shifts/rosters/${id(form, "roster_id")}/shifts`, {
        employee_id: s(form, "employee_id"),
        date: s(form, "date"),
        shift_type_id: opt(s(form, "shift_type_id")),
        post_id: opt(s(form, "post_id")),
        starts_at: opt(s(form, "starts_at")),
        ends_at: opt(s(form, "ends_at")),
        note: s(form, "note"),
      }),
    (out) => {
      const w = (out as { warnings?: { message: string }[] }).warnings ?? [];
      return w.length ? `${t("shifts.saved")} — ${w.map((x) => x.message).join(" · ")}` : undefined;
    },
  );
}

/** F06 — cancel (published: reason required) or delete (draft) a shift. */
export async function cancelShift(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("DELETE", `/shifts/shifts/${id(form)}?reason=${encodeURIComponent(s(form, "reason"))}`, {
      reason: s(form, "reason"),
    }),
  );
}

/** F07 — generate from a cycle and a team. */
export async function generate(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/shifts/rosters/${id(form, "roster_id")}/generate`, {
        team_id: s(form, "team_id"),
        cycle_id: s(form, "cycle_id"),
        post_id: opt(s(form, "post_id")),
      }),
    (out) => {
      const o = out as { created: number; skipped: number } & Refused;
      const head = t("shifts.generated", { created: o.created, skipped: o.skipped });
      const r = refusedText(out);
      return r ? `${head} — ${r}` : head;
    },
  );
}

/** F08 — copy a week onto another. */
export async function copyWeek(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/shifts/rosters/${id(form, "roster_id")}/copy-week`, {
        source: s(form, "source"),
        target: s(form, "target"),
      }),
    (out) => {
      const head = t("shifts.copied", { created: (out as { created: number }).created });
      const r = refusedText(out);
      return r ? `${head} — ${r}` : head;
    },
  );
}

const ROSTER_ACTIONS = ["publish", "lock", "reopen"];

/** F10 — publish, lock, reopen (rights and blocking issues checked by the API). */
export async function rosterAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  if (!ROSTER_ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request("POST", `/shifts/rosters/${id(form, "roster_id")}/${action}`, { reason: s(form, "reason") }),
  );
}

/** F15 — CSV import of shifts, with simulation. */
export async function importShifts(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: t("shifts.chooseFile") };
  const out = new FormData();
  out.append("dry_run", form.get("dry_run") === "on" ? "true" : "false");
  out.append("file", file, file.name);
  let res: { dry_run: boolean; lines: number; created: number; errors: { line: number; error: string }[] };
  try {
    res = await upload(`/shifts/rosters/${id(form, "roster_id")}/import`, out);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  const head = t(res.dry_run ? "shifts.importSimulated" : "shifts.imported", {
    created: res.created,
    errors: res.errors.length,
  });
  const errors = res.errors.map((e) => `L${e.line} : ${e.error}`).join(" · ");
  return res.errors.length ? { error: `${head} — ${errors}` } : { ok: head };
}

/** F11 — swaps: request, answer (colleague), decide (manager, SoD1), cancel (requester). */
export async function requestSwap(_p: FormState, form: FormData): Promise<FormState> {
  const [colleague, theirs] = s(form, "target").split("|");
  return run(() =>
    request("POST", "/shifts/swaps", {
      entity_id: s(form, "entity_id"),
      shift_id: s(form, "shift_id"),
      colleague_id: colleague,
      their_shift_id: opt(theirs ?? ""),
      note: s(form, "note"),
    }),
  );
}

export async function swapAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = s(form, "action");
  const yes = s(form, "yes") === "true";
  const body =
    action === "answer" ? { accept: yes } : action === "decide" ? { approve: yes, note: s(form, "note") } : {};
  if (!["answer", "decide", "cancel"].includes(action)) return { error: "?" };
  return run(() => request("POST", `/shifts/swaps/${id(form)}/${action}`, body));
}

// ── Configuration (F01–F04, F17) ────────────────────────────────────────────────────────────
const REFS = ["shift-types", "posts", "teams", "cycles", "requirements"];

export async function createReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = s(form, "kind");
  if (!REFS.includes(kind)) return { error: "?" };
  const body: Record<string, unknown> = { entity_id: s(form, "entity_id") };
  for (const [k, v] of form.entries()) {
    if (["kind", "entity_id"].includes(k) || k.startsWith("$")) continue;
    if (typeof v === "string" && v.trim() !== "") body[k] = v.trim();
  }
  if (kind === "cycles") {
    body.days = s(form, "pattern")
      .split(/[\s,;]+/)
      .filter(Boolean)
      .map((code) => (code === "-" || code.toUpperCase() === "R" ? "" : code));
    delete body.pattern;
  }
  return run(() => request("POST", `/shifts/${kind}`, body));
}

export async function toggleReference(_p: FormState, form: FormData): Promise<FormState> {
  const kind = s(form, "kind");
  if (!REFS.includes(kind)) return { error: "?" };
  if (kind === "requirements") return run(() => request("DELETE", `/shifts/${kind}/${id(form)}`));
  return run(() => request("PATCH", `/shifts/${kind}/${id(form)}`, { is_active: s(form, "active") === "true" }));
}

export async function teamMember(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("POST", `/shifts/teams/${id(form)}/members`, {
      employee_id: opt(s(form, "employee_id")),
      cycle_offset: s(form, "cycle_offset") || 0,
      remove: opt(s(form, "remove")),
    }),
  );
}

export async function installDefaults(_p: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  return run(
    () =>
      request("POST", `/shifts/config/defaults?entity=${s(form, "entity_id")}`, { entity_id: s(form, "entity_id") }),
    (out) => {
      const counts = Object.entries(out as Record<string, number>).map(([k, v]) => `${k} : ${v}`);
      return counts.length ? `${t("shifts.installed")} — ${counts.join(", ")}` : t("shifts.nothingToInstall");
    },
  );
}
