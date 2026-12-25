import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { analyticReport, axesOf } from "@/lib/analytic";
import { currentEntity } from "@/lib/entity";

import { rebuild } from "./actions";
import { AnalyticTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("analytic.title") };
}

type Search = { axis?: string; start?: string; end?: string };

/** Module 119 — R01: expenses, income and result per section of one axis, rolled up to the parents. */
export default async function AnalyticPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const year = new Date().getFullYear();
  const start = sp.start ?? `${year}-01-01`;
  const end = sp.end ?? `${year}-12-31`;
  let axes, report;
  try {
    axes = await axesOf(entity.id);
    report = axes.data.length ? await analyticReport(entity.id, sp.axis ?? axes.data[0].code, start, end) : null;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!report) {
    return (
      <>
        <ControlPanel crumbs={[{ label: t("analytic.title") }]} />
        <AnalyticTabs current="report" />
        <EmptyState
          title={t("analytic.noAxis")}
          action={
            <Link href="/analytic/settings" className="btn-primary">
              {t("analytic.settings")}
            </Link>
          }
        />
      </>
    );
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency }).format(Number(v));
  const can = (p: string) => report.can.includes(`analytic.${p}`);
  const axis = report.axis.code;
  const href = (patch: Search) =>
    `/analytic?${new URLSearchParams({ axis, start, end, ...patch } as Record<string, string>)}`;
  const roots = report.rows.filter((r) => r.depth === 0);
  const total = (k: "expense" | "income" | "result") => roots.reduce((s, r) => s + Number(r[k]), 0);

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("analytic.title") }]}
        actions={<AddonLink addon="analytic_projects" href="/analytic/projects" label="Projets" />}
      >
        <form className="flex flex-wrap items-end gap-2" aria-label={t("analytic.period")}>
          <input type="hidden" name="axis" value={axis} />
          <Field name="start" type="date" label={t("analytic.from")} defaultValue={start} className="h-8" />
          <Field name="end" type="date" label={t("analytic.to")} defaultValue={end} className="h-8" />
          <button type="submit" className="btn-secondary h-8">
            {t("analytic.apply")}
          </button>
        </form>
      </ControlPanel>
      <AnalyticTabs current="report" />
      <div className="flex flex-col gap-4 p-4">
        <nav aria-label={t("analytic.axes")} className="flex flex-wrap gap-2">
          {axes.data.map((a) => (
            <Link
              key={a.code}
              href={href({ axis: a.code })}
              aria-current={a.code === axis ? "page" : undefined}
              className={a.code === axis ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {a.label}
            </Link>
          ))}
        </nav>

        <div className="flex flex-wrap items-center gap-3">
          {report.to_allocate > 0 ? (
            <Link
              href={`/analytic/lines?axis=${axis}&view=todo&start=${start}&end=${end}`}
              className="btn-secondary h-8"
            >
              <Badge tone="warning">{report.to_allocate}</Badge> {t("analytic.toAllocate")}
            </Link>
          ) : (
            <Badge tone="success">{t("analytic.allAllocated")}</Badge>
          )}
          {can("admin") && (
            <SubmitForm action={rebuild} tone="secondary" label={t("analytic.rebuild")}>
              <p className="text-sm text-muted">{t("analytic.rebuildHint")}</p>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Field name="start" type="date" label={t("analytic.from")} defaultValue={start} required />
              <Field name="end" type="date" label={t("analytic.to")} defaultValue={end} required />
            </SubmitForm>
          )}
        </div>

        {report.rows.length === 0 ? (
          <EmptyState
            title={t("analytic.noSection")}
            action={
              can("admin") ? (
                <Link href="/analytic/settings" className="btn-primary">
                  {t("analytic.settings")}
                </Link>
              ) : undefined
            }
          />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("analytic.reportCaption", { axis: report.axis.label })}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("analytic.section")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("analytic.expense")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("analytic.income")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("analytic.result")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {report.rows.map((r) => (
                  <tr key={r.id} className={`border-b border-line ${r.depth === 0 ? "font-medium" : ""}`}>
                    <th
                      scope="row"
                      className="p-2 text-left font-normal"
                      style={{ paddingInlineStart: `${0.5 + r.depth * 1.25}rem` }}
                    >
                      <Link
                        href={`/analytic/lines?axis=${axis}&section=${r.code}&start=${start}&end=${end}`}
                        className="text-brand hover:underline"
                      >
                        {r.code} — {r.name}
                      </Link>
                      {!r.is_active && <Badge>{t("analytic.archived")}</Badge>}
                    </th>
                    <td className="p-2 text-right tabular-nums">{money(r.expense)}</td>
                    <td className="p-2 text-right tabular-nums">{money(r.income)}</td>
                    <td className={`p-2 text-right tabular-nums ${Number(r.result) < 0 ? "text-danger" : ""}`}>
                      {money(r.result)}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="font-semibold">
                  <th scope="row" className="p-2 text-left">
                    {t("analytic.total")}
                  </th>
                  <td className="p-2 text-right tabular-nums">{money(String(total("expense")))}</td>
                  <td className="p-2 text-right tabular-nums">{money(String(total("income")))}</td>
                  <td className="p-2 text-right tabular-nums">{money(String(total("result")))}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
