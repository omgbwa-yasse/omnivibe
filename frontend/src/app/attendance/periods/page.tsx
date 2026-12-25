import type { Metadata } from "next";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { minutes, periods, timesheets } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

import { periodAction } from "../actions";
import { AttendanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.tabs.periods") };
}

/** F16–F18 — periods, timesheets, closing (sent to payroll) and reopening. */
export default async function PeriodsPage({ searchParams }: { searchParams: Promise<{ period?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let list, sheets;
  try {
    list = await periods(entity.id);
    const current = sp.period ?? list[0]?.id;
    sheets = current ? await timesheets(current).catch(() => []) : [];
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const selected = list.find((p) => p.id === (sp.period ?? list[0]?.id));
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.tabs.periods") }]}
      />
      <AttendanceTabs current="/attendance/periods" />
      <div className="grid gap-4 p-4 lg:grid-cols-4">
        <nav aria-label={t("attendance.tabs.periods")} className="card p-2">
          <ul>
            {list.map((p) => (
              <li key={p.id}>
                <a
                  href={`?period=${p.id}`}
                  aria-current={p.id === selected?.id ? "page" : undefined}
                  className={`flex justify-between rounded px-2 py-1 text-sm ${p.id === selected?.id ? "bg-brand-subtle" : ""}`}
                >
                  {formatDate(p.starts_on, intl)}
                  <Badge tone={p.status === "closed" ? "success" : "info"}>
                    {t(`attendance.periodStatus.${p.status}`)}
                  </Badge>
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <section className="card p-4 lg:col-span-3">
          {selected && (
            <SubmitForm
              action={periodAction}
              label={selected.status === "open" ? t("attendance.closePeriod") : t("attendance.reopenPeriod")}
              tone="secondary"
            >
              <input type="hidden" name="id" value={selected.id} />
              <input type="hidden" name="action" value={selected.status === "open" ? "close" : "reopen"} />
              <Field
                name="reason"
                label={selected.status === "open" ? t("attendance.forceReason") : t("attendance.reason")}
                className="w-72"
              />
            </SubmitForm>
          )}
          <table className="mt-4 w-full text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="p-1.5">{t("attendance.employee")}</th>
                <th className="p-1.5">{t("attendance.worked")}</th>
                <th className="p-1.5">{t("attendance.overtime")}</th>
                <th className="p-1.5">{t("attendance.dayStatus")}</th>
                <th className="p-1.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {sheets.map((s) => (
                <tr key={s.id}>
                  <td className="p-1.5">
                    {s.employee_number} — {s.employee_name}
                  </td>
                  <td className="p-1.5 tabular-nums">{minutes(s.totals.worked_minutes)}</td>
                  <td className="p-1.5 tabular-nums">{minutes(s.totals.overtime_minutes)}</td>
                  <td className="p-1.5">{t(`attendance.sheetStatus.${s.status}`)}</td>
                  <td className="p-1.5">
                    {s.status !== "validated" && selected?.status === "open" && (
                      <SubmitForm action={periodAction} label={t("attendance.validate")} tone="secondary">
                        <input type="hidden" name="id" value={s.id} />
                        <input type="hidden" name="action" value="validate" />
                      </SubmitForm>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {sheets.length === 0 && <p className="text-sm text-muted">{t("attendance.nothing")}</p>}
        </section>
      </div>
    </>
  );
}
