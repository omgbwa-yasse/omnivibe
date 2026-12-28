import type { Metadata } from "next";
import Link from "next/link";

import { AddonLink } from "@/components/addon-link";
import { Plus, Search } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { EMPLOYEE_STATUS_TONE, hrDashboard, listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import { HrTabs } from "./hr-tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("hr.title") };
}

type Search = { q?: string; status?: string; page?: string };
const PER_PAGE = 25;

/** F22 dashboard + S07 employee list. */
export default async function HrPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);

  let loaded;
  try {
    const [list, dash] = await Promise.all([
      listEmployees({
        entity: entity.id,
        q: sp.q,
        status: sp.status,
        limit: PER_PAGE,
        offset: (page - 1) * PER_PAGE,
      }),
      hrDashboard(entity.id).catch(() => null),
    ]);
    loaded = { list, dash };
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const { list, dash } = loaded;
  const pages = Math.max(1, Math.ceil(list.total / PER_PAGE));
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/hr?${p}`;
  };

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("hr.title") }]}
        actions={
          <>
            <AddonLink addon="hr_disciplinary" href="/apps/hr_disciplinary" label="Discipline" />
            <AddonLink addon="hr_documents" href="/apps/hr_documents" label="Attestations" />
            <Link href="/hr/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("hr.new")}
            </Link>
          </>
        }
      >
        <form role="search" className="relative w-60">
          {sp.status && <input type="hidden" name="status" value={sp.status} />}
          <label htmlFor="q" className="sr-only">
            {t("hr.search")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("hr.search")}
            className="input ps-8"
          />
        </form>
      </ControlPanel>
      <HrTabs current="/hr" />

      <div className="flex flex-col gap-4 p-4">
        {dash && dash.deadlines_30d.length > 0 && (
          <section aria-labelledby="deadlines" className="card p-3">
            <h2 id="deadlines" className="mb-2 font-semibold">
              {t("hr.deadlines")}
            </h2>
            <ul className="text-sm">
              {dash.deadlines_30d.map((d, i) => (
                <li key={i}>
                  {formatDate(d.date, intl)} — {d.employee} — {t(`hr.deadlineKind.${d.kind}`)}
                </li>
              ))}
            </ul>
          </section>
        )}

        <nav
          aria-label={t("hr.statusFilter")}
          className="flex w-fit gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {[undefined, "probation", "active", "suspended", "left"].map((st) => (
            <Link
              key={st ?? "all"}
              href={href({ status: st, page: undefined })}
              aria-current={sp.status === st ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${sp.status === st ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {st ? t(`hr.status.${st}`) : t("hr.all")}
            </Link>
          ))}
        </nav>

        {list.data.length === 0 ? (
          <div className="card">
            <EmptyState title={t("hr.empty")} />
          </div>
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-2">{t("hr.fields.number")}</th>
                  <th className="p-2">{t("hr.fields.name")}</th>
                  <th className="p-2">{t("hr.fields.job")}</th>
                  <th className="p-2">{t("hr.fields.unit")}</th>
                  <th className="p-2">{t("hr.fields.hiredOn")}</th>
                  <th className="p-2">{t("hr.fields.status")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {list.data.map((e) => (
                  <tr key={e.id}>
                    <td className="p-2 font-mono">{e.number}</td>
                    <td className="p-2">
                      <Link href={`/hr/${e.id}`} className="font-medium text-brand hover:underline">
                        {e.full_name}
                      </Link>
                    </td>
                    <td className="p-2">{e.job_name ?? "—"}</td>
                    <td className="p-2">{e.unit_name ?? "—"}</td>
                    <td className="p-2">{e.hired_on ? formatDate(e.hired_on, intl) : "—"}</td>
                    <td className="p-2">
                      <Badge tone={EMPLOYEE_STATUS_TONE[e.status]}>{t(`hr.status.${e.status}`)}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {pages > 1 && (
          <nav aria-label={t("hr.pagination")} className="flex gap-2 text-sm">
            {page > 1 && (
              <Link href={href({ page: String(page - 1) })} className="btn-secondary" rel="prev">
                ← {t("common.previous")}
              </Link>
            )}
            <span className="self-center tabular-nums">
              {page} / {pages}
            </span>
            {page < pages && (
              <Link href={href({ page: String(page + 1) })} className="btn-secondary" rel="next">
                {t("common.next")} →
              </Link>
            )}
          </nav>
        )}
      </div>
    </>
  );
}
