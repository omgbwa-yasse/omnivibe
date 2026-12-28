import type { Metadata } from "next";
import Link from "next/link";
import { AddonLink } from "@/components/addon-link";
import { BarChart3, Bell, CalendarCog, ChevronLeft, ChevronRight, Download, Lock, Plus } from "lucide-react";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  calendarContext,
  listCalendars,
  listEvents,
  type CalendarContext,
  type CalendarRow,
  type EventRow,
} from "@/lib/api";
import {
  days,
  isDate,
  lastDay,
  layoutDay,
  minutesOf,
  onDay,
  range,
  shift,
  todayIn,
  wallDate,
  wallTime,
  type View,
} from "@/lib/calendar";
import { NoEntity, currentEntity } from "@/lib/entity";
import { intlLocale } from "@/i18n";

import { acknowledgeReminder } from "./actions";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.title") };
}

type Search = { view?: string; date?: string; hide?: string; invited?: string; cancelled?: string };
const VIEWS: View[] = ["day", "week", "month", "list"];
const HOUR_PX = 48;

/** F07 — agenda: day, week, month and list views over the visible calendars (A11, A12); F08 reminders. */
export default async function CalendarPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, locale } = await getT();
  let ctx: CalendarContext;
  let calendars: CalendarRow[];
  let events: EventRow[];
  let entityId = 0;
  let view: View;
  let date: string;
  let from: string;
  let to: string;
  const hidden = new Set((sp.hide ?? "").split(",").filter(Boolean));
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [ctx, calendars] = await Promise.all([calendarContext(entity.id), listCalendars(entity.id)]);
    view = VIEWS.includes(sp.view as View) ? (sp.view as View) : ctx.settings.default_view;
    date = isDate(sp.date) ? sp.date : todayIn(ctx.settings.timezone);
    ({ from, to } = range(view, date, ctx.settings.week_start));
    const shown = calendars.filter((c) => !hidden.has(c.id)).map((c) => c.id);
    events = await listEvents(entity.id, {
      start: from,
      end: to,
      ...(sp.invited ? { invited: "true" } : {}),
      ...(sp.cancelled ? { cancelled: "true" } : {}),
    });
    events = events.filter(
      (e) => shown.includes(e.calendar_id) || e.my_response !== null || !calendars.some((c) => c.id === e.calendar_id),
    );
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const today = todayIn(ctx.settings.timezone);
  const fmt = (d: string, o: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(intlLocale(locale), { ...o, timeZone: "UTC" }).format(new Date(`${d}T12:00:00Z`));
  const href = (patch: Partial<Search>) => {
    const q = new URLSearchParams(
      Object.entries({ view, date, hide: sp.hide, invited: sp.invited, cancelled: sp.cancelled, ...patch }).filter(
        ([, v]) => v,
      ) as [string, string][],
    );
    return `/calendar?${q}`;
  };
  const toggle = (id: string) => {
    const next = new Set(hidden);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    return href({ hide: [...next].join(",") || undefined });
  };
  const title =
    view === "month"
      ? fmt(date, { month: "long", year: "numeric" })
      : view === "day"
        ? fmt(date, { weekday: "long", day: "numeric", month: "long", year: "numeric" })
        : `${fmt(from, { day: "numeric", month: "short" })} – ${fmt(lastDayOf(to), { day: "numeric", month: "short", year: "numeric" })}`;
  const canAdd = ctx.rights.includes("calendar.add_event");

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("calendar.title") }]}
        actions={
          <>
            <AddonLink addon="calendar_rooms" href="/apps/calendar_rooms" label="Salles et matériel" />
            <AddonLink addon="calendar_video" href="/apps/calendar_video" label="Visioconférences" />
            <AddonLink addon="calendar_recurrence" href="/apps/calendar_recurrence" label="Récurrences" />
            {canAdd ? (
              <Link href={`/calendar/new?date=${date}`} className="btn-primary">
                <Plus className="size-4" aria-hidden /> {t("calendar.new")}
              </Link>
            ) : undefined}
          </>
        }
      >
        <nav aria-label={t("calendar.navigation")} className="flex items-center gap-1">
          <Link
            href={href({ date: shift(view, date, -1) })}
            className="btn-secondary px-1.5"
            aria-label={t("calendar.previous")}
          >
            <ChevronLeft className="size-4" aria-hidden />
          </Link>
          <Link href={href({ date: today })} className="btn-secondary">
            {t("calendar.today")}
          </Link>
          <Link
            href={href({ date: shift(view, date, 1) })}
            className="btn-secondary px-1.5"
            aria-label={t("calendar.next")}
          >
            <ChevronRight className="size-4" aria-hidden />
          </Link>
        </nav>
      </ControlPanel>

      {ctx.due_reminders.length > 0 && (
        <section
          aria-labelledby="reminders"
          className="mx-4 mt-4 rounded-lg border border-warning/40 bg-warning-subtle p-3 text-sm"
        >
          <h2 id="reminders" className="mb-2 flex items-center gap-2 font-medium text-warning-text">
            <Bell className="size-4" aria-hidden /> {t("calendar.reminders.title")}
          </h2>
          <ul className="space-y-1">
            {ctx.due_reminders.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-2">
                <Link href={`/calendar/${r.event_id}`} className="font-medium hover:underline">
                  {r.title}
                </Link>
                <span className="text-muted">
                  {fmt(wallDate(r.start), { weekday: "short", day: "numeric", month: "short" })} {wallTime(r.start)}
                </span>
                <form action={acknowledgeReminder}>
                  <input type="hidden" name="id" value={r.id} />
                  <ConfirmButton className="text-xs text-brand hover:underline">
                    {t("calendar.reminders.acknowledge")}
                  </ConfirmButton>
                </form>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="grid gap-4 p-4 lg:grid-cols-[220px_1fr]">
        <aside className="flex flex-col gap-4 text-sm">
          <nav
            aria-label={t("calendar.views.label")}
            className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {VIEWS.map((v) => (
              <Link
                key={v}
                href={href({ view: v })}
                aria-current={v === view ? "page" : undefined}
                className={`flex-1 rounded-md px-2 py-1 text-center ${v === view ? "bg-brand-subtle font-medium text-brand" : "text-muted hover:text-fg"}`}
              >
                {t(`calendar.views.${v}`)}
              </Link>
            ))}
          </nav>
          <section aria-labelledby="cals" className="card p-3">
            <h2 id="cals" className="mb-2 font-medium">
              {t("calendar.calendars")}
            </h2>
            <ul className="space-y-1">
              {calendars.map((c) => (
                <li key={c.id}>
                  <Link
                    href={toggle(c.id)}
                    className="flex items-center gap-2 hover:underline"
                    aria-pressed={!hidden.has(c.id)}
                  >
                    <span
                      className="inline-block size-3 shrink-0 rounded-sm border"
                      style={{ background: hidden.has(c.id) ? "transparent" : c.color, borderColor: c.color }}
                      aria-hidden
                    />
                    <span className={hidden.has(c.id) ? "text-muted" : ""}>{c.name}</span>
                    <span className="sr-only">{hidden.has(c.id) ? t("calendar.hidden") : t("calendar.shown")}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
          <section aria-labelledby="filters" className="card space-y-1 p-3">
            <h2 id="filters" className="mb-1 font-medium">
              {t("calendar.filters")}
            </h2>
            <Link
              href={href({ invited: sp.invited ? undefined : "1" })}
              aria-pressed={!!sp.invited}
              className="block hover:underline"
            >
              {sp.invited ? "☑" : "☐"} {t("calendar.invitedOnly")}
            </Link>
            <Link
              href={href({ cancelled: sp.cancelled ? undefined : "1" })}
              aria-pressed={!!sp.cancelled}
              className="block hover:underline"
            >
              {sp.cancelled ? "☑" : "☐"} {t("calendar.showCancelled")}
            </Link>
          </section>
          <div className="flex flex-col gap-1">
            <Link href="/calendar/calendars" className="flex items-center gap-2 text-brand hover:underline">
              <CalendarCog className="size-4" aria-hidden /> {t("calendar.manage")}
            </Link>
            {ctx.rights.includes("calendar.report") && (
              <Link href="/calendar/reports" className="flex items-center gap-2 text-brand hover:underline">
                <BarChart3 className="size-4" aria-hidden /> {t("calendar.reports.title")}
              </Link>
            )}
            {ctx.settings.ics && (
              <a
                href={`/calendar/export?entity=${entityId}&start=${from}&end=${to}`}
                className="flex items-center gap-2 text-brand hover:underline"
              >
                <Download className="size-4" aria-hidden /> {t("calendar.exportIcs")}
              </a>
            )}
          </div>
        </aside>

        <section aria-labelledby="period" className="card overflow-x-auto">
          <h1 id="period" className="border-b border-line px-4 py-3 text-lg font-medium first-letter:uppercase">
            {title}
          </h1>
          {view === "list" ? (
            <ListView events={events} t={t} fmt={fmt} />
          ) : view === "month" ? (
            <MonthView events={events} from={from} to={to} date={date} today={today} fmt={fmt} t={t} canAdd={canAdd} />
          ) : (
            <TimeGrid
              events={events}
              daysShown={days(from, to)}
              today={today}
              fmt={fmt}
              t={t}
              startHour={Math.max(
                0,
                Math.min(
                  Number(ctx.settings.workday_start.slice(0, 2)) - 1,
                  ...events.filter((e) => !e.all_day).map((e) => Math.floor(minutesOf(e.start) / 60)),
                ),
              )}
              endHour={Math.min(
                24,
                Math.max(
                  Number(ctx.settings.workday_end.slice(0, 2)) + 2,
                  ...events
                    .filter((e) => !e.all_day && wallDate(e.end) === wallDate(e.start))
                    .map((e) => Math.ceil(minutesOf(e.end) / 60)),
                ),
              )}
              canAdd={canAdd}
            />
          )}
        </section>
      </div>
    </>
  );
}

const lastDayOf = (to: string) => new Date(Date.parse(`${to}T12:00:00Z`) - 86_400_000).toISOString().slice(0, 10);

type T = import("i18next").TFunction;
type Fmt = (d: string, o: Intl.DateTimeFormatOptions) => string;

function EventChip({ ev, t, compact = false }: { ev: EventRow; t: T; compact?: boolean }) {
  const cancelled = ev.status === "cancelled";
  return (
    <Link
      href={`/calendar/${ev.id}`}
      className={`block truncate rounded px-1.5 py-0.5 text-xs text-white hover:opacity-90 ${ev.status === "tentative" ? "border border-dashed border-white/80" : ""} ${cancelled ? "line-through opacity-60" : ""}`}
      style={{ background: ev.color }}
      title={`${ev.all_day ? t("calendar.allDay") : `${wallTime(ev.start)}–${wallTime(ev.end)}`} ${ev.title}`}
    >
      {!ev.all_day && !compact && <span className="me-1 tabular-nums">{wallTime(ev.start)}</span>}
      {ev.masked && <Lock className="me-1 inline size-3" aria-hidden />}
      {ev.title}
      {ev.my_response === "invited" && (
        <span className="ms-1" aria-label={t("calendar.awaitingAnswer")}>
          •
        </span>
      )}
    </Link>
  );
}

function TimeGrid(props: {
  events: EventRow[];
  daysShown: string[];
  today: string;
  fmt: Fmt;
  t: T;
  startHour: number;
  endHour: number;
  canAdd: boolean;
}) {
  const { events, daysShown, today, fmt, t, startHour, endHour, canAdd } = props;
  const hours = Array.from({ length: endHour - startHour }, (_, i) => startHour + i);
  const cols = `56px repeat(${daysShown.length}, minmax(${daysShown.length > 1 ? 110 : 200}px, 1fr))`;
  return (
    <div className="min-w-fit">
      <div className="grid border-b border-line text-xs" style={{ gridTemplateColumns: cols }}>
        <div />
        {daysShown.map((d) => (
          <div
            key={d}
            className={`border-s border-line px-2 py-1.5 text-center ${d === today ? "font-semibold text-brand" : "text-muted"}`}
          >
            {fmt(d, { weekday: "short", day: "numeric" })}
          </div>
        ))}
        <div className="px-1 py-1 text-end text-[10px] text-muted">{t("calendar.allDay")}</div>
        {daysShown.map((d) => (
          <div key={d} className="min-h-6 space-y-0.5 border-s border-line p-0.5">
            {events
              .filter((e) => (e.all_day || wallDate(e.start) !== wallDate(e.end)) && onDay(e, d))
              .map((e) => (
                <EventChip key={e.id} ev={e} t={t} compact />
              ))}
          </div>
        ))}
      </div>
      <div className="grid" style={{ gridTemplateColumns: cols }}>
        <div>
          {hours.map((h) => (
            <div key={h} className="pe-1 text-end text-[10px] text-muted tabular-nums" style={{ height: HOUR_PX }}>
              {String(h).padStart(2, "0")}:00
            </div>
          ))}
        </div>
        {daysShown.map((d) => (
          <div
            key={d}
            className={`relative border-s border-line ${d === today ? "bg-brand-subtle/30" : ""}`}
            style={{ height: hours.length * HOUR_PX }}
          >
            {hours.map((h) =>
              canAdd ? (
                <Link
                  key={h}
                  href={`/calendar/new?date=${d}&time=${String(h).padStart(2, "0")}:00`}
                  className="block border-t border-line/60 hover:bg-gray-50 dark:hover:bg-gray-900"
                  style={{ height: HOUR_PX }}
                  aria-label={t("calendar.newAt", { day: d, hour: `${h}:00` })}
                  tabIndex={-1}
                />
              ) : (
                <div key={h} className="border-t border-line/60" style={{ height: HOUR_PX }} />
              ),
            )}
            {(() => {
              const timed = events.filter((e) => !e.all_day && wallDate(e.start) === d && wallDate(e.end) === d);
              const layout = layoutDay(timed);
              return timed.map((e) => {
                const { col, cols } = layout.get(e.id) ?? { col: 0, cols: 1 };
                const top = ((minutesOf(e.start) - startHour * 60) / 60) * HOUR_PX;
                const height = Math.max(20, ((minutesOf(e.end) - minutesOf(e.start)) / 60) * HOUR_PX - 2);
                return (
                  <div
                    key={e.id}
                    className="absolute px-0.5"
                    style={{ top, height, left: `${(col / cols) * 100}%`, width: `${100 / cols}%` }}
                  >
                    <Link
                      href={`/calendar/${e.id}`}
                      className={`block h-full overflow-hidden rounded px-1.5 py-0.5 text-xs text-white shadow-sm hover:opacity-90 ${e.status === "tentative" ? "border-2 border-dashed border-white/80" : ""} ${e.status === "cancelled" ? "line-through opacity-60" : ""}`}
                      style={{ background: e.color }}
                    >
                      <span className="block font-medium">
                        {e.masked && <Lock className="me-1 inline size-3" aria-hidden />}
                        {e.title}
                        {e.my_response === "invited" && (
                          <span className="ms-1" aria-label={t("calendar.awaitingAnswer")}>
                            •
                          </span>
                        )}
                      </span>
                      <span className="tabular-nums opacity-90">
                        {wallTime(e.start)}–{wallTime(e.end)}
                      </span>
                      {e.location && <span className="block truncate opacity-90">{e.location}</span>}
                    </Link>
                  </div>
                );
              });
            })()}
          </div>
        ))}
      </div>
    </div>
  );
}

function MonthView(props: {
  events: EventRow[];
  from: string;
  to: string;
  date: string;
  today: string;
  fmt: Fmt;
  t: T;
  canAdd: boolean;
}) {
  const { events, from, to, date, today, fmt, t, canAdd } = props;
  const all = days(from, to);
  return (
    <div className="grid min-w-[700px] grid-cols-7">
      {all.slice(0, 7).map((d) => (
        <div key={d} className="border-b border-line px-2 py-1 text-center text-xs text-muted">
          {fmt(d, { weekday: "short" })}
        </div>
      ))}
      {all.map((d) => {
        const dayEvents = events.filter((e) => onDay(e, d));
        return (
          <div
            key={d}
            className={`min-h-24 border-b border-s border-line p-1 ${d.slice(0, 7) !== date.slice(0, 7) ? "bg-gray-50 dark:bg-gray-900/40" : ""}`}
          >
            <div className="group mb-1 flex items-center justify-between">
              <Link
                href={`/calendar?view=day&date=${d}`}
                className={`grid size-7 place-items-center rounded-full text-xs ${d === today ? "bg-brand font-semibold text-white" : "text-muted hover:bg-brand-subtle"}`}
              >
                {Number(d.slice(8, 10))}
              </Link>
              {canAdd && (
                <Link
                  href={`/calendar/new?date=${d}`}
                  className="grid size-7 place-items-center rounded-md text-muted opacity-0 group-hover:opacity-100 hover:bg-brand-subtle hover:text-brand focus:opacity-100"
                  aria-label={t("calendar.newOn", { date: fmt(d, { dateStyle: "long" }) })}
                >
                  <Plus className="size-4" aria-hidden />
                </Link>
              )}
            </div>
            <div className="space-y-0.5">
              {dayEvents.slice(0, 4).map((e) => (
                <EventChip key={e.id} ev={e} t={t} />
              ))}
              {dayEvents.length > 4 && (
                <Link href={`/calendar?view=day&date=${d}`} className="block text-xs text-muted hover:underline">
                  {t("calendar.more", { count: dayEvents.length - 4 })}
                </Link>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function ListView({ events, t, fmt }: { events: EventRow[]; t: T; fmt: Fmt }) {
  if (events.length === 0) return <EmptyState title={t("calendar.empty")} />;
  const byDay = new Map<string, EventRow[]>();
  for (const e of events) byDay.set(wallDate(e.start), [...(byDay.get(wallDate(e.start)) ?? []), e]);
  return (
    <ul className="divide-y divide-line">
      {[...byDay.entries()].map(([d, evs]) => (
        <li key={d} className="px-4 py-3">
          <h2 className="mb-2 text-sm font-medium first-letter:uppercase">
            {fmt(d, { weekday: "long", day: "numeric", month: "long" })}
          </h2>
          <ul className="space-y-2">
            {evs.map((e) => (
              <li key={e.id} className="flex items-start gap-3 text-sm">
                <span className="w-24 shrink-0 text-muted tabular-nums">
                  {e.all_day ? t("calendar.allDay") : `${wallTime(e.start)}–${wallTime(e.end)}`}
                  {e.all_day && lastDay(e) !== d && (
                    <span className="block text-xs">→ {fmt(lastDay(e), { day: "numeric", month: "short" })}</span>
                  )}
                </span>
                <span className="mt-1.5 size-2.5 shrink-0 rounded-full" style={{ background: e.color }} aria-hidden />
                <span className="min-w-0">
                  <Link
                    href={`/calendar/${e.id}`}
                    className={`font-medium hover:underline ${e.status === "cancelled" ? "line-through" : ""}`}
                  >
                    {e.title}
                  </Link>
                  <span className="block text-xs text-muted">
                    {[e.location, e.calendar_name, e.status !== "confirmed" ? t(`calendar.status.${e.status}`) : ""]
                      .filter(Boolean)
                      .join(" · ")}
                  </span>
                </span>
              </li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}
