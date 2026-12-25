import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { NC_TONE, ncs, qualityRefs, type NcRow } from "@/lib/quality";

import { DeclareForm } from "./forms";
import { QualityTabs } from "./tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("quality.title") };
}

type Search = { scope?: "mine" | "declared"; state?: "done"; q?: string };

/** F03 — non-conformities and complaints, the R01 figures for quality managers, and the form to declare. */
export default async function QualityPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: NcRow[] = [];
  let entityId = 0;
  let categories: { value: number; label: string }[] = [];
  let procs: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [list, refs] = await Promise.all([
      ncs({ entity: entity.id, scope: sp.scope, state: sp.state ?? "open", q: sp.q, limit: 100 }),
      qualityRefs(entity.id),
    ]);
    rows = list.data;
    categories = refs.categories.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.label }));
    procs = refs.processes.map((p) => ({ value: p.id, label: p.label }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/quality?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("quality.title") }]}>
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("quality.search")}
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("quality.search")}
            className="input"
          />
        </form>
      </ControlPanel>
      <QualityTabs current="nc" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("quality.declare")}>
          <DeclareForm entityId={entityId} categories={categories} processes={procs} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("quality.scope.label")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "mine", "declared"] as const).map((s) => (
                <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                  {t(`quality.scope.${s ?? "all"}`)}
                </Link>
              ))}
            </nav>
            <nav aria-label={t("quality.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
              <Link href={href({ state: undefined })} className={chip(!sp.state)}>
                {t("quality.open")}
              </Link>
              <Link href={href({ state: "done" })} className={chip(sp.state === "done")}>
                {t("quality.finished")}
              </Link>
            </nav>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("quality.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((n) => (
                <li key={n.id} className="flex items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/quality/nc/${n.id}`} className="font-medium text-brand hover:underline">
                      <span className="font-mono">{n.number}</span> · {n.title}
                    </Link>
                    <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                      <span>{t(`quality.source.${n.source}`)}</span>
                      {n.process_label && <span>{n.process_label}</span>}
                      <span>{formatDate(n.detected_on, intl)}</span>
                      {n.owner_name && <span>{n.owner_name}</span>}
                    </p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    {n.severity !== "minor" && <Badge tone="danger">{t(`quality.severity.${n.severity}`)}</Badge>}
                    <Badge tone={NC_TONE[n.status]}>{t(`quality.status.${n.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
