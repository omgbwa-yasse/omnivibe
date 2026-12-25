"use client";

import Link from "next/link";
import { startTransition, useActionState, useState } from "react";
import { CalendarSearch, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { CalendarContext, CalendarRow, EventDetail } from "@/lib/api";
import { addDays, lastDay, wallDate, wallTime } from "@/lib/calendar";

import { checkConflicts, createEvent, updateEvent, type ConflictState } from "./actions";

const REMINDER_CHOICES = [0, 5, 10, 15, 30, 60, 120, 1440, 2880];

function plusMinutes(time: string, minutes: number): { time: string; days: number } {
  const total = Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5)) + minutes;
  const d = Math.floor(total / 1440);
  const m = total - d * 1440;
  return { time: `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`, days: d };
}

/** F02 / F05 — create or edit an event; F03 — check availability before saving. */
export function EventForm(props: {
  entityId: number;
  ctx: CalendarContext;
  calendars: CalendarRow[];
  event?: EventDetail;
  date: string;
  time?: string;
}) {
  const { entityId, ctx, calendars, event, date, time } = props;
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(event ? updateEvent : createEvent, {});
  const [conflictState, check, checking] = useActionState<ConflictState, FormData>(checkConflicts, {});
  const [allDay, setAllDay] = useState(event?.all_day ?? false);
  const err = (f: string) => fieldError(state, f);

  const startTime = event ? wallTime(event.start) : (time ?? ctx.settings.workday_start);
  const end = plusMinutes(startTime, ctx.settings.default_duration);
  const startDate = event ? wallDate(event.start) : date;
  const endDate = event ? (event.all_day ? lastDay(event) : wallDate(event.end)) : addDays(date, end.days);
  const endTime = event ? wallTime(event.end) : end.time;
  const writable = calendars.filter((c) => c.can_write || c.id === event?.calendar_id);
  const invited = new Set(event?.participants.filter((p) => p.user_id).map((p) => p.user_id));
  const externals = (event?.participants ?? [])
    .filter((p) => !p.user_id)
    .map((p) => (p.external_email ? `${p.name} <${p.external_email}>` : p.name))
    .join("\n");
  const reminders = new Set(event ? event.my_reminders : ctx.settings.reminders);

  return (
    <ActionForm action={action} state={state} className="grid gap-4 lg:grid-cols-[1fr_300px]" noValidate>
      <div className="card flex flex-col gap-4 p-6">
        <FormAlert state={state} />
        <input type="hidden" name="entity_id" value={entityId} />
        {event && <input type="hidden" name="id" value={event.id} />}
        <Field
          name="title"
          label={t("calendar.form.title")}
          required
          defaultValue={event?.title}
          error={err("title")}
          maxLength={200}
        />
        <Select
          name="calendar_id"
          label={t("calendar.form.calendar")}
          defaultValue={event?.calendar_id ?? writable.find((c) => c.kind === "personal")?.id}
          error={err("calendar")}
          options={writable.map((c) => ({ value: c.id, label: c.name }))}
        />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="all_day" checked={allDay} onChange={(e) => setAllDay(e.target.checked)} />
          {t("calendar.form.allDay")}
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            name="start_date"
            type="date"
            label={t("calendar.form.startDate")}
            required
            defaultValue={startDate}
            error={err("start_date")}
          />
          {!allDay && (
            <Field
              name="start_time"
              type="time"
              label={t("calendar.form.startTime")}
              required
              defaultValue={startTime}
            />
          )}
          <Field
            name="end_date"
            type="date"
            label={t("calendar.form.endDate")}
            required
            defaultValue={endDate}
            error={err("end_date")}
          />
          {!allDay && (
            <Field name="end_time" type="time" label={t("calendar.form.endTime")} required defaultValue={endTime} />
          )}
        </div>
        <p className="-mt-2 text-xs text-muted">{t("calendar.form.zone", { zone: ctx.settings.timezone })}</p>
        <Field name="location" label={t("calendar.form.location")} defaultValue={event?.location} maxLength={200} />
        <Select
          name="category_id"
          label={t("calendar.form.category")}
          placeholder={t("calendar.form.noCategory")}
          defaultValue={event?.category_id ?? ""}
          error={err("category")}
          options={ctx.categories.map((c) => ({ value: c.id, label: c.label }))}
        />
        <TextArea
          name="description"
          label={t("calendar.form.description")}
          defaultValue={event?.description}
          rows={4}
          maxLength={5000}
        />
        <div className="flex flex-wrap gap-6 text-sm">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              name="private"
              defaultChecked={(event?.visibility ?? ctx.settings.default_visibility) === "private"}
            />
            {t("calendar.form.private")}
          </label>
          {!event && (
            <label className="flex items-center gap-2">
              <input type="checkbox" name="tentative" />
              {t("calendar.form.tentative")}
            </label>
          )}
        </div>
        <div className="flex justify-end gap-2">
          <Link href={event ? `/calendar/${event.id}` : "/calendar"} className="btn-secondary">
            {t("calendar.form.cancel")}
          </Link>
          <button type="submit" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("calendar.form.save")}
          </button>
        </div>
      </div>

      <div className="flex flex-col gap-4">
        <fieldset className="card p-4">
          <legend className="px-1 font-medium">{t("calendar.form.participants")}</legend>
          {err("participants") && <p className="mb-2 text-sm text-danger-text">{err("participants")}</p>}
          <ul className="max-h-60 space-y-1 overflow-y-auto text-sm">
            {ctx.members.map((m) => (
              <li key={m.id}>
                <label className="flex items-center gap-2">
                  <input type="checkbox" name="participants" value={m.id} defaultChecked={invited.has(m.id)} />
                  {m.name}
                </label>
              </li>
            ))}
          </ul>
          <TextArea
            name="externals"
            label={t("calendar.form.externals")}
            hint={t("calendar.form.externalsHint")}
            defaultValue={externals}
            error={err("externals")}
            rows={3}
            className="mt-3"
          />
          <button
            type="button"
            onClick={(e) => {
              const form = e.currentTarget.form;
              if (form) startTransition(() => check(new FormData(form)));
            }}
            className="btn-secondary mt-3 w-full justify-center"
            disabled={checking}
          >
            <CalendarSearch className="size-4" aria-hidden /> {t("calendar.form.checkAvailability")}
          </button>
          {conflictState.checked && (
            <div role="status" className="mt-2 text-sm">
              {conflictState.error ? (
                <p className="text-danger-text">{conflictState.error}</p>
              ) : conflictState.conflicts?.length ? (
                <>
                  <p className={conflictState.policy === "block" ? "text-danger-text" : "text-warning-text"}>
                    {t(
                      conflictState.policy === "block" ? "calendar.form.conflictsBlock" : "calendar.form.conflictsWarn",
                      {
                        count: conflictState.conflicts.length,
                      },
                    )}
                  </p>
                  <ul className="mt-1 space-y-0.5 text-xs text-muted">
                    {conflictState.conflicts.map((c, i) => (
                      <li key={`${c.event_id}-${c.user_id}-${i}`}>
                        {c.user} — {c.title} ({wallTime(c.start)}–{wallTime(c.end)})
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p className="text-success-text dark:text-green-300">{t("calendar.form.noConflict")}</p>
              )}
            </div>
          )}
        </fieldset>
        {!event && (
          <fieldset className="card p-4">
            <legend className="px-1 font-medium">{t("calendar.form.reminders")}</legend>
            {err("reminders") && <p className="mb-2 text-sm text-danger-text">{err("reminders")}</p>}
            <div className="grid grid-cols-2 gap-1 text-sm">
              {REMINDER_CHOICES.map((m) => (
                <label key={m} className="flex items-center gap-2">
                  <input type="checkbox" name="reminders" value={m} defaultChecked={reminders.has(m)} />
                  {t("calendar.minutesBefore", { count: m })}
                </label>
              ))}
            </div>
          </fieldset>
        )}
      </div>
    </ActionForm>
  );
}
