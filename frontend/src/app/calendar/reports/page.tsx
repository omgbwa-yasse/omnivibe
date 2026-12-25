import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { intlLocale } from "@/i18n";
import { calendarContext, calendarReports } from "@/lib/api";
import { addDays, isDate, todayIn } from "@/lib/calendar";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.reports.title") };
}

/** R01 activity of the calendars, R02 answers to invitations (calendar.report). */
export default async function CalendarReportsPage({
  searchParams,
}: {
  searchParams: Promise<{ from?: string; to?: string }>;
}) {
  const sp = await searchParams;
  const { t, locale } = await getT();
  let data: Awaited<ReturnType<typeof calendarReports>>;
  let from = "";
  let to = "";
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const ctx = await calendarContext(entity.id);
    const today = todayIn(ctx.settings.timezone);
    from = isDate(sp.from) ? sp.from : `${today.slice(0, 8)}01`;
    to = isDate(sp.to) ? sp.to : addDays(from, 31);
    data = await calendarReports(entity.id, from, to);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const pct = (v: number) =>
    new Intl.NumberFormat(intlLocale(locale), { style: "percent", maximumFractionDigits: 1 }).format(v);
  const num = (v: number) => new Intl.NumberFormat(intlLocale(locale), { maximumFractionDigits: 1 }).format(v);
  const a = data.answers;

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("calendar.title"), href: "/calendar" }, { label: t("calendar.reports.title") }]}
      >
        <form className="flex flex-wrap items-end gap-2 text-sm">
          <label className="flex flex-col">
            {t("calendar.reports.from")}
            <input type="date" name="from" defaultValue={from} className="input" />
          </label>
          <label className="flex flex-col">
            {t("calendar.reports.to")}
            <input type="date" name="to" defaultValue={to} className="input" />
          </label>
          <ConfirmButton className="btn-secondary">{t("calendar.reports.apply")}</ConfirmButton>
        </form>
      </ControlPanel>
      <div className="grid gap-4 p-4">
        <section className="card overflow-x-auto" aria-labelledby="r01">
          <h1 id="r01" className="px-4 pt-4 text-lg font-medium">
            R01 — {t("calendar.reports.activity")}
          </h1>
          {data.activity.length === 0 ? (
            <EmptyState title={t("calendar.empty")} />
          ) : (
            <table className="mt-3 w-full text-sm">
              <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                <tr>
                  {["calendar", "events", "hours", "cancelled", "cancelRate"].map((c) => (
                    <th
                      key={c}
                      scope="col"
                      className={`px-3 py-2 font-medium ${c === "calendar" ? "text-start" : "text-end"}`}
                    >
                      {t(`calendar.reports.${c}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.activity.map((r) => (
                  <tr key={r.calendar} className="border-t border-line">
                    <td className="px-3 py-2">{r.calendar}</td>
                    <td className="px-3 py-2 text-end tabular-nums">{r.events}</td>
                    <td className="px-3 py-2 text-end tabular-nums">{num(r.hours)}</td>
                    <td className="px-3 py-2 text-end tabular-nums">{r.cancelled}</td>
                    <td className="px-3 py-2 text-end tabular-nums">{pct(r.cancel_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        <section className="card p-4" aria-labelledby="r02">
          <h2 id="r02" className="mb-3 text-lg font-medium">
            R02 — {t("calendar.reports.answers")}
          </h2>
          <dl className="grid gap-4 sm:grid-cols-3 lg:grid-cols-5">
            {[
              ["sent", String(a.sent)],
              ["answerRate", pct(a.answer_rate)],
              ["acceptRate", pct(a.accept_rate)],
              ["answered", String(a.answered)],
              ["avgDelay", a.avg_answer_hours === null ? "—" : `${num(a.avg_answer_hours)} h`],
            ].map(([k, v]) => (
              <div key={k} className="rounded-lg border border-line p-3">
                <dt className="text-xs text-muted">{t(`calendar.reports.${k}`)}</dt>
                <dd className="text-2xl font-medium tabular-nums">{v}</dd>
              </div>
            ))}
          </dl>
        </section>
      </div>
    </>
  );
}
