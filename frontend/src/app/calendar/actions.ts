"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { eventAction, request, type ConflictRow, type EventDetail } from "@/lib/api";

/** "Nom <email>" or "Nom" per line → external participants. */
function externals(raw: string) {
  return raw
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean)
    .map((l) => {
      const m = l.match(/^(.*?)\s*<([^>]+)>\s*$/);
      return m ? { name: m[1].trim(), email: m[2].trim() } : { name: l, email: "" };
    });
}

/** Form → API body. Times are wall times of the entity (the API applies its time zone, RG11). */
function eventBody(form: FormData) {
  const allDay = form.get("all_day") === "on";
  const startDate = String(form.get("start_date") ?? "");
  const endDate = String(form.get("end_date") ?? "") || startDate;
  const body: Record<string, unknown> = {
    title: String(form.get("title") ?? ""),
    calendar_id: String(form.get("calendar_id") ?? "") || null,
    location: String(form.get("location") ?? ""),
    description: String(form.get("description") ?? ""),
    category_id: form.get("category_id") ? Number(form.get("category_id")) : null,
    visibility: form.get("private") === "on" ? "private" : "public",
    all_day: allDay,
    start: allDay ? `${startDate}T00:00` : `${startDate}T${form.get("start_time") || "00:00"}`,
    end: allDay ? `${nextDay(endDate)}T00:00` : `${endDate}T${form.get("end_time") || "00:00"}`,
    participants: form.getAll("participants").map(Number),
    externals: externals(String(form.get("externals") ?? "")),
  };
  return body;
}

function nextDay(date: string): string {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return date;
  const d = new Date(`${date}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10);
}

/** Error keys of the API (start, end…) are shown on the matching inputs of the form. */
function mapFields(state: FormState): FormState {
  if (!state.fields) return state;
  const f = { ...state.fields };
  if (f.start) f.start_date = f.start;
  if (f.end) f.end_date = f.end;
  return { ...state, fields: f };
}

/** F02 — create (A01–A04). */
export async function createEvent(_prev: FormState, form: FormData): Promise<FormState> {
  const body = {
    ...eventBody(form),
    entity_id: Number(form.get("entity_id")),
    tentative: form.get("tentative") === "on",
    reminders: form.getAll("reminders").map(Number),
  };
  let id: string;
  try {
    id = (await request<EventDetail>("POST", "/calendar/events", body)).id;
  } catch (err) {
    return mapFields(await toFormState(err));
  }
  redirect(`/calendar/${id}`);
}

/** F05 — edit (A08). */
export async function updateEvent(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  try {
    await request<EventDetail>("PATCH", `/calendar/events/${encodeURIComponent(id)}`, eventBody(form));
  } catch (err) {
    return mapFields(await toFormState(err));
  }
  redirect(`/calendar/${id}`);
}

export type ConflictState = { conflicts?: ConflictRow[]; policy?: string; checked?: boolean; error?: string };

/** F03 — overlaps before saving (reads the same form). */
export async function checkConflicts(_prev: ConflictState, form: FormData): Promise<ConflictState> {
  const body = eventBody(form);
  try {
    const r = await request<{ policy: string; conflicts: ConflictRow[] }>("POST", "/calendar/events/conflicts", {
      entity_id: Number(form.get("entity_id")),
      start: body.start,
      end: body.end,
      participants: body.participants,
      exclude_event_id: String(form.get("id") ?? "") || null,
    });
    return { ...r, checked: true };
  } catch (err) {
    return { error: (await toFormState(err)).error, checked: true };
  }
}

/** Transitions of 05-etats (confirm, cancel), answers (A06) and personal reminders (F08). */
export async function eventTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "");
  try {
    if (action === "confirm") await eventAction(id, "confirm");
    else if (action === "cancel") await eventAction(id, "cancel", { reason: String(form.get("reason") ?? "") });
    else if (action === "answer")
      await eventAction(id, "answer", {
        response: String(form.get("response") ?? ""),
        comment: String(form.get("comment") ?? ""),
      });
    else if (action === "reminders")
      await eventAction(id, "reminders", { minutes: form.getAll("minutes").map(Number) });
    else return { error: t("errors.generic") };
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("calendar.actions.done") };
}

/** F08.3 — acknowledge a due reminder. */
export async function acknowledgeReminder(form: FormData): Promise<void> {
  await request("POST", `/calendar/reminders/${Number(form.get("id"))}/acknowledge`, {});
  refresh();
}

/** F01 — calendars (A14, A15). */
export async function saveCalendar(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = String(form.get("id") ?? "");
  try {
    if (id) {
      await request("PATCH", `/calendar/calendars/${encodeURIComponent(id)}`, {
        name: String(form.get("name") ?? ""),
        color: String(form.get("color") ?? ""),
        visibility: String(form.get("visibility") ?? "members"),
      });
    } else {
      await request("POST", "/calendar/calendars", {
        entity_id: Number(form.get("entity_id")),
        kind: String(form.get("kind") ?? "unit"),
        unit_id: form.get("unit_id") ? Number(form.get("unit_id")) : null,
        name: String(form.get("name") ?? ""),
        color: String(form.get("color") ?? "#2563eb"),
        visibility: String(form.get("visibility") ?? "") || undefined,
      });
    }
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("calendar.actions.done") };
}

export async function toggleCalendar(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = String(form.get("id") ?? "");
  const action = form.get("action") === "reactivate" ? "reactivate" : "deactivate";
  try {
    await request("POST", `/calendar/calendars/${encodeURIComponent(id)}/${action}`, {});
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("calendar.actions.done") };
}
