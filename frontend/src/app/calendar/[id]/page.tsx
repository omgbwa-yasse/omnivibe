import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CalendarDays, Download, Lock, MapPin, Pencil, Users } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { intlLocale } from "@/i18n";
import {
  calendarContext,
  eventHistory,
  getEvent,
  type CalendarContext,
  type EventDetail,
  type HistoryRow,
} from "@/lib/api";
import { lastDay, wallDate, wallTime } from "@/lib/calendar";
import { formatDateTime } from "@/lib/labels";
import { ApiNotFoundError } from "@/lib/outlet";

import { EventActionPanel } from "./action-panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.event") };
}

const RESPONSE_TONE = { invited: "neutral", accepted: "success", declined: "danger", tentative: "warning" } as const;

/** A07 — event record: details, participants and answers, history; actions listed by the API. */
export default async function EventPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, locale } = await getT();
  let ev: EventDetail;
  let ctx: CalendarContext;
  let history: HistoryRow[] = [];
  try {
    ev = await getEvent(id);
    [ctx, history] = await Promise.all([calendarContext(ev.entity_id), eventHistory(id)]);
  } catch (error) {
    if (error instanceof ApiNotFoundError) notFound();
    return <ApiErrorState error={error} />;
  }
  const fmt = (d: string) =>
    new Intl.DateTimeFormat(intlLocale(locale), {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "UTC",
    }).format(new Date(`${d}T12:00:00Z`));
  const when = ev.all_day
    ? lastDay(ev) === wallDate(ev.start)
      ? `${fmt(wallDate(ev.start))} · ${t("calendar.allDay")}`
      : `${fmt(wallDate(ev.start))} → ${fmt(lastDay(ev))}`
    : wallDate(ev.start) === wallDate(ev.end)
      ? `${fmt(wallDate(ev.start))} · ${wallTime(ev.start)}–${wallTime(ev.end)}`
      : `${fmt(wallDate(ev.start))} ${wallTime(ev.start)} → ${fmt(wallDate(ev.end))} ${wallTime(ev.end)}`;
  const category = ctx.categories.find((c) => c.id === ev.category_id);
  const counts = ev.participants.reduce<Record<string, number>>(
    (a, p) => ({ ...a, [p.response]: (a[p.response] ?? 0) + 1 }),
    {},
  );

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("calendar.title"), href: `/calendar?date=${wallDate(ev.start)}` }, { label: ev.title }]}
      >
        {ev.allowed_actions.includes("update") && (
          <Link href={`/calendar/${ev.id}/edit`} className="btn-secondary">
            <Pencil className="size-4" aria-hidden /> {t("calendar.edit")}
          </Link>
        )}
        {ctx.settings.ics && (
          <a href={`/calendar/${ev.id}/ics`} className="btn-secondary">
            <Download className="size-4" aria-hidden /> {t("calendar.downloadIcs")}
          </a>
        )}
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(ev.status)}
          steps={flowSteps("event", String(ev.status), (v) => t(`calendar.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_320px]">
        <div className="flex flex-col gap-4">
          <section className="card p-6" aria-labelledby="ev-title">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              {ev.visibility === "private" && (
                <Badge tone="neutral">
                  <Lock className="me-1 inline size-3" aria-hidden />
                  {t("calendar.private")}
                </Badge>
              )}
              {category && (
                <span className="inline-flex items-center gap-1 text-xs text-muted">
                  <span className="size-2.5 rounded-full" style={{ background: category.color }} aria-hidden />{" "}
                  {category.label}
                </span>
              )}
            </div>
            <h1 id="ev-title" className={`text-xl font-medium ${ev.status === "cancelled" ? "line-through" : ""}`}>
              {ev.title}
            </h1>
            <dl className="mt-4 space-y-2 text-sm">
              <div className="flex gap-2">
                <dt className="sr-only">{t("calendar.when")}</dt>
                <CalendarDays className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
                <dd className="first-letter:uppercase">{when}</dd>
              </div>
              {ev.location && (
                <div className="flex gap-2">
                  <dt className="sr-only">{t("calendar.form.location")}</dt>
                  <MapPin className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden />
                  <dd>{ev.location}</dd>
                </div>
              )}
              <div className="flex gap-2 text-muted">
                <dt>{t("calendar.form.calendar")} :</dt>
                <dd>{ev.calendar_name}</dd>
              </div>
              <div className="flex gap-2 text-muted">
                <dt>{t("calendar.organizer")} :</dt>
                <dd>{ev.organizer_name}</dd>
              </div>
            </dl>
            {ev.masked && (
              <p className="mt-4 rounded-md bg-gray-50 p-3 text-sm text-muted dark:bg-gray-900">
                {t("calendar.maskedHint")}
              </p>
            )}
            {ev.description && <p className="mt-4 whitespace-pre-line text-sm">{ev.description}</p>}
            {ev.status === "cancelled" && ev.cancel_reason && (
              <p className="mt-4 rounded-md bg-danger-subtle p-3 text-sm text-danger-text">
                {t("calendar.cancelledBecause")} {ev.cancel_reason}
              </p>
            )}
          </section>

          {!ev.masked && (
            <section className="card p-6" aria-labelledby="participants">
              <h2 id="participants" className="mb-3 flex items-center gap-2 font-medium">
                <Users className="size-4" aria-hidden /> {t("calendar.form.participants")}
                <span className="text-xs font-normal text-muted">
                  {(["accepted", "tentative", "declined", "invited"] as const)
                    .filter((r) => counts[r])
                    .map((r) => `${counts[r]} ${t(`calendar.response.${r}`).toLowerCase()}`)
                    .join(" · ")}
                </span>
              </h2>
              {ev.participants.length === 0 ? (
                <p className="text-sm text-muted">{t("calendar.noParticipant")}</p>
              ) : (
                <ul className="divide-y divide-line text-sm">
                  {ev.participants.map((p) => (
                    <li key={p.id} className="flex flex-wrap items-center gap-2 py-2">
                      <span className="me-auto">
                        {p.name}
                        {!p.user_id && <span className="ms-1 text-xs text-muted">({t("calendar.external")})</span>}
                        {p.comment && <span className="block text-xs text-muted">« {p.comment} »</span>}
                      </span>
                      {p.user_id && (
                        <Badge tone={RESPONSE_TONE[p.response]}>{t(`calendar.response.${p.response}`)}</Badge>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {history.length > 0 && (
            <section className="card p-6" aria-labelledby="history">
              <h2 id="history" className="mb-3 font-medium">
                {t("calendar.history")}
              </h2>
              <ol className="space-y-2 text-sm">
                {history.map((h, i) => (
                  <li key={`${h.at}-${i}`} className="flex flex-wrap gap-x-2">
                    <span className="text-muted tabular-nums">{formatDateTime(h.at, locale)}</span>
                    <span className="font-medium">
                      {t(`calendar.audit.${h.action.replace("calendar.", "")}`, { defaultValue: h.action })}
                    </span>
                    <span className="text-muted">{h.actor}</span>
                  </li>
                ))}
              </ol>
            </section>
          )}
        </div>
        <aside className="card h-fit p-4">
          <h2 className="mb-3 font-medium">{t("calendar.actions.title")}</h2>
          <EventActionPanel event={ev} />
        </aside>
      </div>
    </>
  );
}
