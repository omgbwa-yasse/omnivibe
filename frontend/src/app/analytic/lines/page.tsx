import type { Metadata } from "next";
import Link from "next/link";

import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { analyticLines, axesOf, openLines, sectionsOf } from "@/lib/analytic";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

import { allocate } from "../actions";
import { ShareFields } from "../share-fields";
import { AnalyticTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("analytic.tabs.lines") };
}

type Search = { axis?: string; view?: string; section?: string; start?: string; end?: string; offset?: string };

/** Module 119 — analytic lines of an axis, and the posted lines still to allocate (F05, R02). */
export default async function AnalyticLinesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const todo = sp.view === "todo";
  const offset = Math.max(Number(sp.offset) || 0, 0);
  let axes, sections, lines, open;
  try {
    axes = await axesOf(entity.id);
    const axis = sp.axis ?? axes.data[0]?.code;
    [sections, lines, open] = await Promise.all([
      sectionsOf(entity.id, axis),
      todo ? null : analyticLines(entity.id, axis, sp.start, sp.end, offset, sp.section),
      todo ? openLines(entity.id, axis, sp.start, sp.end) : null,
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const axis = sp.axis ?? axes.data[0]?.code ?? "";
  const canAllocate = axes.can.includes("analytic.allocate");
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency }).format(Number(v));
  const href = (patch: Search) =>
    `/analytic/lines?${new URLSearchParams(
      Object.fromEntries(
        Object.entries({ axis, view: sp.view, start: sp.start, end: sp.end, ...patch }).filter(([, v]) => v),
      ) as Record<string, string>,
    )}`;
  const rows = lines?.data ?? [];

  return (
    <>
      <ControlPanel crumbs={[{ label: t("analytic.title"), href: "/analytic" }, { label: t("analytic.tabs.lines") }]} />
      <AnalyticTabs current="lines" />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          {axes.data.map((a) => (
            <Link
              key={a.code}
              href={href({ axis: a.code, section: undefined })}
              aria-current={a.code === axis ? "page" : undefined}
              className={a.code === axis ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {a.label}
            </Link>
          ))}
          <span className="mx-2 h-6 w-px bg-line" aria-hidden />
          <Link
            href={href({ view: undefined })}
            aria-current={!todo ? "page" : undefined}
            className={!todo ? "btn-primary h-8" : "btn-secondary h-8"}
          >
            {t("analytic.distributed")}
          </Link>
          <Link
            href={href({ view: "todo", section: undefined })}
            aria-current={todo ? "page" : undefined}
            className={todo ? "btn-primary h-8" : "btn-secondary h-8"}
          >
            {t("analytic.toAllocate")}
          </Link>
          {sp.section && (
            <Link href={href({ section: undefined })} className="btn-secondary h-8">
              {t("analytic.section")} : {sp.section} ✕
            </Link>
          )}
        </div>

        {todo && open ? (
          open.data.length === 0 ? (
            <EmptyState title={t("analytic.allAllocated")} />
          ) : (
            <ul className="card divide-y divide-line">
              {open.data.map((l) => (
                <li key={l.id} className="flex flex-wrap items-center gap-3 p-3 text-sm">
                  <span className="text-muted">{formatDate(l.date, intl)}</span>
                  <span className="font-mono">{l.account}</span>
                  <span className="min-w-0 flex-1">
                    {l.label} <span className="text-muted">· {l.entry_number}</span>
                  </span>
                  <strong className="tabular-nums">{money(l.amount)}</strong>
                  {canAllocate && sections.data.length > 0 && (
                    <SubmitForm action={allocate} tone="secondary" label={t("analytic.allocate")}>
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="axis" value={axis} />
                      <input type="hidden" name="line_id" value={l.id} />
                      <p className="text-sm">
                        {l.account} · {l.label} · <strong>{money(l.amount)}</strong>
                      </p>
                      <ShareFields
                        sections={sections.data}
                        legend={t("analytic.shares")}
                        hint={t("analytic.sharesHint")}
                      />
                    </SubmitForm>
                  )}
                </li>
              ))}
            </ul>
          )
        ) : rows.length === 0 ? (
          <EmptyState title={t("common.nothingYet")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("analytic.tabs.lines")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("accounting.date")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("analytic.section")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("analytic.account")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("accounting.label")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    %
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("accounting.amount")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("analytic.source")}
                  </th>
                  {canAllocate && (
                    <th scope="col" className="p-2">
                      <span className="sr-only">{t("analytic.allocate")}</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {rows.map((l) => (
                  <tr key={l.id} className="border-b border-line">
                    <td className="p-2 whitespace-nowrap">{formatDate(l.date, intl)}</td>
                    <td className="p-2">
                      {l.section} — {l.section_name}
                    </td>
                    <td className="p-2 font-mono">{l.account}</td>
                    <td className="p-2">
                      {l.label} <span className="text-muted">· {l.entry_number}</span>
                    </td>
                    <td className="p-2 text-right tabular-nums">{Number(l.percent)}</td>
                    <td className="p-2 text-right tabular-nums">{money(l.amount)}</td>
                    <td className="p-2">
                      <Badge tone={l.source === "manual" ? "info" : l.source === "suspense" ? "warning" : undefined}>
                        {t(`analytic.sources.${l.source}`)}
                      </Badge>
                    </td>
                    {canAllocate && (
                      <td className="p-2">
                        {l.source !== "reversal" && (
                          <SubmitForm action={allocate} tone="secondary" label={t("analytic.reallocate")}>
                            <input type="hidden" name="entity_id" value={entity.id} />
                            <input type="hidden" name="axis" value={axis} />
                            <input type="hidden" name="line_id" value={l.journal_line_id} />
                            <p className="text-sm text-muted">{t("analytic.reallocateHint")}</p>
                            <ShareFields
                              sections={sections.data}
                              legend={t("analytic.shares")}
                              hint={t("analytic.sharesHint")}
                            />
                          </SubmitForm>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {lines && lines.total > lines.offset + lines.limit && (
          <Link href={href({ offset: String(lines.offset + lines.limit) })} className="btn-secondary h-8 self-start">
            {t("common.next")}
          </Link>
        )}
      </div>
    </>
  );
}
