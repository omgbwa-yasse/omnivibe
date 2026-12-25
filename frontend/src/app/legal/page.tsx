import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { RISK_TONE, STATUS_TONE, legalRefs, matters, type LegalRefs, type MatterRow } from "@/lib/legal";

import { AdviceForm, OpenForm } from "./forms";
import { LegalTabs } from "./tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("legal.title") };
}

type Search = { scope?: "mine" | "requested"; state?: "done" | "all"; kind?: string; q?: string };

/** F02/F03 — matters the user may see, R02/R04 figures, and the forms to open or to ask. */
export default async function LegalPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: MatterRow[] = [];
  let entityId = 0;
  let refs: LegalRefs;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await legalRefs(entity.id);
    rows = (
      await matters({
        entity: entity.id,
        scope: sp.scope,
        state: sp.state ?? "open",
        kind: sp.kind,
        q: sp.q,
        limit: 100,
      })
    ).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const money = (v: string | null, currency: string) =>
    v === null
      ? "—"
      : new Intl.NumberFormat(intl, { style: "currency", currency, maximumFractionDigits: 0 }).format(Number(v));
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/legal?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  const canOpen = refs.rights.handle || refs.rights.handle_unit;
  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("legal.title") }]}>
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("legal.search")}
          </label>
          <input id="q" name="q" type="search" defaultValue={sp.q} placeholder={t("legal.search")} className="input" />
        </form>
      </ControlPanel>
      <LegalTabs current="matters" manage={refs.rights.manage} />
      <div className="flex justify-end gap-2 px-4 pt-4">
        {canOpen && (
          <DialogSlot label={t("legal.newMatter")}>
            <OpenForm
              entityId={entityId}
              types={refs.types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }))}
              jurisdictions={refs.jurisdictions
                .filter((j) => j.is_active)
                .map((j) => ({ value: j.id, label: j.label }))}
            />
          </DialogSlot>
        )}
        {refs.rights.request && (
          <DialogSlot label={t("legal.askTitle")} hint={t("legal.askHint")}>
            <AdviceForm entityId={entityId} />
          </DialogSlot>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("legal.scope.label")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "mine", "requested"] as const).map((s) => (
                <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                  {t(`legal.scope.${s ?? "all"}`)}
                </Link>
              ))}
            </nav>
            <nav
              aria-label={t("legal.kindLabel")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "litigation", "pre_litigation", "advice", "regulatory"] as const).map((k) => (
                <Link key={k ?? "all"} href={href({ kind: k })} className={chip(sp.kind === k)}>
                  {k ? t(`legal.kind.${k}`) : t("legal.scope.all")}
                </Link>
              ))}
            </nav>
            <nav aria-label={t("legal.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
              {([undefined, "done", "all"] as const).map((s) => (
                <Link key={s ?? "open"} href={href({ state: s })} className={chip(sp.state === s)}>
                  {t(`legal.stateFilter.${s ?? "open"}`)}
                </Link>
              ))}
            </nav>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("legal.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((m) => (
                <li key={m.id} className="flex items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/legal/${m.id}`} className="font-medium text-brand hover:underline">
                      <span className="font-mono">{m.number}</span> · {m.title}
                    </Link>
                    <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                      <span>{m.type_label}</span>
                      {m.owner_name && <span>{m.owner_name}</span>}
                      {m.requester_name && <span>{t("legal.askedBy", { name: m.requester_name })}</span>}
                      {m.jurisdiction_label && <span>{m.jurisdiction_label}</span>}
                      {m.claimed_amount && Number(m.claimed_amount) > 0 && (
                        <span>{money(m.claimed_amount, m.currency)}</span>
                      )}
                      <span>{formatDate(m.created_at, intl)}</span>
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap justify-end gap-2">
                    {m.confidential && <Badge tone="danger">{t("legal.confidential")}</Badge>}
                    {m.risk && m.kind !== "advice" && (
                      <Badge tone={RISK_TONE[m.risk]}>{t(`legal.risk.${m.risk}`)}</Badge>
                    )}
                    <Badge tone={STATUS_TONE[m.status]}>{t(`legal.status.${m.status}`)}</Badge>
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
