import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { assetDetail, assetsOf, categoriesOf } from "@/lib/fixed-assets";

import { assetAction, deleteAsset, updateAsset } from "../actions";
import { AssetFields } from "../fields";
import { STATE_TONE } from "../status";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.title") };
}

/** Module 30 — one asset: identity, depreciation plan (RG02–RG04), disposal (RG05–RG06), revaluation (RG07). */
export default async function AssetPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let a, cats, all;
  try {
    [a, cats, all] = await Promise.all([assetDetail(id), categoriesOf(entity.id), assetsOf(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string | null) =>
    v === null
      ? "—"
      : new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
          Number(v),
        );
  const date = (v: string | null) => (v ? new Date(v).toLocaleDateString(intl) : "—");
  const can = (p: string) => a.can.includes(`fixed_assets.${p}`);
  const draft = a.state === "draft";
  const live = a.state === "in_service";
  const mains = all.data
    .filter((x) => !x.parent_id && x.id !== a.id)
    .map((x) => ({ value: x.id, label: `${x.number || "—"} ${x.name}` }));
  const today = new Date().toISOString().slice(0, 10);
  const hidden = (action: string) => (
    <>
      <input type="hidden" name="id" value={a.id} />
      <input type="hidden" name="action" value={action} />
    </>
  );
  const facts: [string, React.ReactNode][] = [
    ["fixedAssets.category", a.category],
    ["fixedAssets.acquired", date(a.acquisition_date)],
    ["fixedAssets.inService", date(a.in_service_date)],
    [
      "fixedAssets.method",
      `${t(`fixedAssets.methods.${a.method}`)} · ${t("fixedAssets.yearsCount", { count: a.years })}`,
    ],
    ["fixedAssets.location", a.location || "—"],
    ["fixedAssets.holder", a.holder || "—"],
    ["fixedAssets.serial", a.serial_number || "—"],
    ["fixedAssets.supplier", [a.supplier, a.invoice_reference].filter(Boolean).join(" · ") || "—"],
  ];

  return (
    <>
      <ControlPanel crumbs={[{ label: t("fixedAssets.title"), href: "/fixed-assets" }, { label: a.number || a.name }]}>
        <div className="flex flex-wrap gap-2">
          {draft && can("manage") && (
            <SubmitForm action={assetAction} label={t("fixedAssets.putInService")}>
              {hidden("in-service")}
              <p className="text-sm text-muted">{t("fixedAssets.putInServiceHint")}</p>
              <Field name="date" type="date" label={t("fixedAssets.inService")} defaultValue={a.acquisition_date} />
            </SubmitForm>
          )}
          {(draft || live) && can("manage") && (
            <SubmitForm action={updateAsset} tone="secondary" label={t("fixedAssets.edit")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <AssetFields t={t} categories={cats.data} mains={mains} a={a} />
            </SubmitForm>
          )}
          {live && can("dispose") && (
            <>
              <SubmitForm action={assetAction} tone="secondary" label={t("fixedAssets.sell")}>
                {hidden("dispose")}
                <p className="text-sm text-muted">{t("fixedAssets.sellHint")}</p>
                <Field name="date" type="date" label={t("fixedAssets.date")} required defaultValue={today} />
                <Field name="price" label={t("fixedAssets.price")} inputMode="decimal" required />
                <Field
                  name="counterpart_account"
                  label={t("fixedAssets.counterpart")}
                  hint={t("fixedAssets.counterpartHint")}
                  required
                  defaultValue="521"
                />
                <Field name="reason" label={t("fixedAssets.buyer")} />
              </SubmitForm>
              <SubmitForm action={assetAction} tone="secondary" label={t("fixedAssets.scrap")}>
                {hidden("scrap")}
                <p className="text-sm text-muted">{t("fixedAssets.scrapHint")}</p>
                <Field name="date" type="date" label={t("fixedAssets.date")} required defaultValue={today} />
                <Field name="reason" label={t("fixedAssets.reason")} required />
              </SubmitForm>
              <SubmitForm action={assetAction} tone="secondary" label={t("fixedAssets.revalue")}>
                {hidden("revalue")}
                <p className="text-sm text-muted">{t("fixedAssets.revalueHint", { value: money(a.book_value) })}</p>
                <Field name="date" type="date" label={t("fixedAssets.date")} required defaultValue={today} />
                <Field name="new_value" label={t("fixedAssets.newValue")} inputMode="decimal" required />
                <Field name="reason" label={t("fixedAssets.reason")} required />
              </SubmitForm>
            </>
          )}
          <AddonLink addon="fixed_assets_maintenance" href={`/fixed-assets/${a.id}/maintenance`} label="Maintenance" />
          {draft && can("manage") && (
            <SubmitForm action={deleteAsset} tone="secondary" label={t("fixedAssets.delete")}>
              <input type="hidden" name="id" value={a.id} />
            </SubmitForm>
          )}
        </div>
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(a.state)}
          steps={flowSteps("fixedAsset", String(a.state), (v) => t(`fixedAssets.states.${v}`))}
        />
      </div>

      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-lg font-semibold">{a.name}</h1>
          {a.parent && (
            <Link href={`/fixed-assets/${a.parent_id}`} className="text-sm text-brand hover:underline">
              {t("fixedAssets.componentOf", { asset: a.parent })}
            </Link>
          )}
        </div>

        <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {(
            [
              ["fixedAssets.gross", a.gross],
              ["fixedAssets.accumulated", a.accumulated],
              ["fixedAssets.bookValue", a.book_value],
              ["fixedAssets.salvage", a.salvage_value],
            ] as const
          ).map(([k, v]) => (
            <div key={k} className="card p-3">
              <dt className="text-xs text-muted">{t(k)}</dt>
              <dd className="text-lg font-semibold tabular-nums">{money(v)}</dd>
            </div>
          ))}
        </dl>

        {(a.state === "disposed" || a.state === "scrapped") && (
          <div className="card flex flex-wrap gap-4 p-3 text-sm">
            <span>{t("fixedAssets.disposedOn", { date: date(a.disposal_date) })}</span>
            {a.state === "disposed" && (
              <span>
                {t("fixedAssets.price")} : {money(a.disposal_price)}
              </span>
            )}
            <span className={Number(a.disposal_result) < 0 ? "text-danger-text" : "text-success-text"}>
              {t(Number(a.disposal_result) < 0 ? "fixedAssets.loss" : "fixedAssets.gain")} : {money(a.disposal_result)}
            </span>
            {a.disposal_reason && <span className="text-muted">{a.disposal_reason}</span>}
            {a.disposal_entry && <span className="font-mono text-xs">{a.disposal_entry}</span>}
          </div>
        )}

        <dl className="card grid grid-cols-1 gap-x-6 gap-y-2 p-3 text-sm sm:grid-cols-2">
          {facts.map(([k, v]) => (
            <div key={k} className="flex gap-2">
              <dt className="w-40 shrink-0 text-muted">{t(k)}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>

        <section className="card overflow-x-auto" aria-labelledby="h-plan">
          <h2 id="h-plan" className="p-3 font-medium">
            {t("fixedAssets.plan")}
          </h2>
          {a.plan.length === 0 ? (
            <p className="p-3 text-sm text-muted">{t(draft ? "fixedAssets.planAfterService" : "fixedAssets.noPlan")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("fixedAssets.year")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.date")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.depreciation")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.accumulated")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.bookValue")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.state")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {a.plan.map((l) => (
                  <tr key={l.id} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      {l.year}
                    </th>
                    <td className="p-2">{date(l.date)}</td>
                    <td className="p-2 text-right tabular-nums">{money(l.amount)}</td>
                    <td className="p-2 text-right tabular-nums">{money(l.cumulative)}</td>
                    <td className="p-2 text-right tabular-nums">{money(l.book_value)}</td>
                    <td className="p-2">
                      {l.state === "posted" ? (
                        <Badge tone="success">
                          {t("fixedAssets.postedLine")} {l.entry_number}
                        </Badge>
                      ) : (
                        <Badge tone="neutral">{t("fixedAssets.plannedLine")}</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {a.components.length > 0 && (
          <section className="card" aria-labelledby="h-components">
            <h2 id="h-components" className="p-3 font-medium">
              {t("fixedAssets.components")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {a.components.map((c) => (
                <li key={c.id} className="flex flex-wrap items-center gap-3 p-3">
                  <Link href={`/fixed-assets/${c.id}`} className="text-brand hover:underline">
                    {c.number} {c.name}
                  </Link>
                  <Badge tone={STATE_TONE[c.state]}>{t(`fixedAssets.states.${c.state}`)}</Badge>
                  <span className="ml-auto tabular-nums">{money(c.book_value)}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {a.revaluations.length > 0 && (
          <section className="card" aria-labelledby="h-reval">
            <h2 id="h-reval" className="p-3 font-medium">
              {t("fixedAssets.revaluations")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {a.revaluations.map((r) => (
                <li key={r.date + r.new_value} className="flex flex-wrap gap-3 p-3">
                  <span>{date(r.date)}</span>
                  <span className="tabular-nums">
                    {money(r.previous_value)} → {money(r.new_value)}
                  </span>
                  <span className="text-muted">{r.reason}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
