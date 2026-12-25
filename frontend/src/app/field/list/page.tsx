import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { PRIORITY_TONE, STATUS_TONE, interventions, type InterventionRow } from "@/lib/field";
import { formatDateTime } from "@/lib/labels";

import { FieldTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("field.tabs.list") };
}

type Search = { scope?: "mine" | "requested"; state?: "done" | "all"; q?: string };

/** S07 — every intervention the user may see (RG08), with filters. */
export default async function FieldListPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: InterventionRow[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    rows = (await interventions({ entity: entity.id, scope: sp.scope, state: sp.state ?? "open", q: sp.q, limit: 100 }))
      .data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/field/list?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("field.title"), href: "/field" }, { label: t("field.tabs.list") }]}>
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("field.search")}
          </label>
          <input id="q" name="q" type="search" defaultValue={sp.q} placeholder={t("field.search")} className="input" />
        </form>
      </ControlPanel>
      <FieldTabs current="list" />
      <div className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap gap-2">
          <nav
            aria-label={t("field.scope.label")}
            className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "mine", "requested"] as const).map((s) => (
              <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                {t(`field.scope.${s ?? "all"}`)}
              </Link>
            ))}
          </nav>
          <nav aria-label={t("field.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
            {([undefined, "done", "all"] as const).map((s) => (
              <Link key={s ?? "open"} href={href({ state: s })} className={chip(sp.state === s)}>
                {t(`field.stateFilter.${s ?? "open"}`)}
              </Link>
            ))}
          </nav>
        </div>
        {rows.length === 0 ? (
          <div className="card">
            <EmptyState title={t("field.empty")} />
          </div>
        ) : (
          <ul className="card divide-y divide-line">
            {rows.map((i) => (
              <li key={i.id} className="flex items-start gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <Link href={`/field/${i.id}`} className="font-medium text-brand hover:underline">
                    <span className="font-mono">{i.number}</span> · {i.title}
                  </Link>
                  <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                    <span>{i.customer_name}</span>
                    <span>{i.city || i.site_name}</span>
                    <span>{i.type_label}</span>
                    {i.technician_name && <span>{i.technician_name}</span>}
                    {i.scheduled_start && <span>{formatDateTime(i.scheduled_start, intl)}</span>}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  {i.priority !== "normal" && (
                    <Badge tone={PRIORITY_TONE[i.priority]}>{t(`field.priority.${i.priority}`)}</Badge>
                  )}
                  <Badge tone={STATUS_TONE[i.status]}>{t(`field.status.${i.status}`)}</Badge>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
