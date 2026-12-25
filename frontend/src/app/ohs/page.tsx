import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";
import { dashboard, INCIDENT_TONE, KINDS, KIND_TONE, me, type Kpis } from "@/lib/ohs";

import { ppeStep, reportIncident } from "./actions";
import { OhsTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.title") };
}

/** F04 report an incident (everyone), F12 indicators (HSE, management), own PPE and incidents. */
export default async function OhsHome({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const { year } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let mine;
  try {
    mine = await me(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const r = mine.rights;
  let k: Kpis | null = null;
  if (r.report || r.manage) k = await dashboard(entity.id, year).catch(() => null);
  const sites = mine.sites.filter((s) => s.is_active);
  const zones = sites.flatMap((s) =>
    s.zones.filter((z) => z.is_active).map((z) => ({ value: z.id, label: `${s.name} / ${z.name}` })),
  );
  const max = k ? Math.max(1, ...k.monthly.map((m) => m.incidents)) : 1;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title") }]} />
      <OhsTabs current="/ohs" rights={r} />
      <div className="space-y-4 p-4">
        {k && (
          <section aria-labelledby="kpi" className="space-y-3">
            <h2 id="kpi" className="text-lg font-semibold">
              {t("ohs.kpi.title", { year: k.year })}
            </h2>
            <p className="text-xs text-muted">{t("ohs.kpi.hint", { headcount: k.headcount, hours: k.hours })}</p>
            <div className="card p-4">
              <h3 className="mb-2 text-sm font-semibold">{t("ohs.kpi.monthly")}</h3>
              <div className="flex h-32 items-end gap-2" role="img" aria-label={t("ohs.kpi.monthly")}>
                {k.monthly.map((m) => (
                  <div key={m.month} className="flex flex-1 flex-col items-center gap-1">
                    <div className="flex w-full flex-col-reverse" style={{ height: "6.5rem" }}>
                      <div
                        className="w-full rounded-t bg-brand/60"
                        style={{ height: `${(100 * (m.incidents - m.lost_time)) / max}%` }}
                        title={`${m.incidents}`}
                      />
                      <div
                        className="w-full bg-danger"
                        style={{ height: `${(100 * m.lost_time) / max}%` }}
                        title={`${m.lost_time}`}
                      />
                    </div>
                    <span className="text-xs text-muted">{m.month}</span>
                  </div>
                ))}
              </div>
              <p className="mt-1 text-xs text-muted">{t("ohs.kpi.legend")}</p>
            </div>
          </section>
        )}

        {r.declare && (
          <section aria-labelledby="declare" className="card p-4">
            <h2 id="declare" className="mb-1 text-lg font-semibold">
              {t("ohs.report.title")}
            </h2>
            <p className="mb-3 text-sm text-muted">{t("ohs.report.hint")}</p>
            {sites.length === 0 ? (
              <p className="text-sm text-muted">{t("ohs.noSite")}</p>
            ) : (
              <SubmitForm action={reportIncident} label={t("ohs.report.submit")} inline>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Select
                  name="kind"
                  label={t("ohs.kind")}
                  required
                  placeholder=""
                  options={KINDS.map((x) => ({ value: x, label: t(`ohs.kinds.${x}`) }))}
                />
                <Select
                  name="site_id"
                  label={t("ohs.site")}
                  required
                  placeholder=""
                  options={sites.map((s) => ({ value: s.id, label: s.name }))}
                />
                {zones.length > 0 && <Select name="zone_id" label={t("ohs.zone")} placeholder="" options={zones} />}
                <Field name="occurred_at" label={t("ohs.occurredAt")} type="datetime-local" required />
                <Field name="title" label={t("ohs.titleField")} required className="w-72" maxLength={200} />
                <TextArea name="description" label={t("ohs.description")} required className="w-full" />
                <TextArea name="immediate_measures" label={t("ohs.immediateMeasures")} className="w-full" rows={2} />
              </SubmitForm>
            )}
          </section>
        )}

        {mine.incidents.length > 0 && (
          <section aria-labelledby="mine" className="card p-4">
            <h2 id="mine" className="mb-2 text-lg font-semibold">
              {t("ohs.myIncidents")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {mine.incidents.map((i) => (
                <li key={i.id} className="flex flex-wrap items-center gap-3 py-1.5">
                  <Link href={`/ohs/incidents/${i.id}`} className="font-mono text-brand underline">
                    {i.number}
                  </Link>
                  <span>{i.title}</span>
                  <Badge tone={KIND_TONE[i.kind] ?? "neutral"}>{t(`ohs.kinds.${i.kind}`)}</Badge>
                  <Badge tone={INCIDENT_TONE[i.status] ?? "neutral"}>{t(`ohs.status.${i.status}`)}</Badge>
                  <span className="ml-auto text-muted">{formatDateTime(i.occurred_at, intl)}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {mine.ppe.length > 0 && (
          <section aria-labelledby="myppe" className="card p-4">
            <h2 id="myppe" className="mb-2 text-lg font-semibold">
              {t("ohs.myPpe")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {mine.ppe.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-3 py-1.5">
                  <span className="font-medium">{x.item}</span>
                  {x.size && <span className="text-muted">{x.size}</span>}
                  <span>{formatDate(x.issued_on, intl)}</span>
                  {x.renew_on && (
                    <span className={x.renew_due ? "text-danger-text" : "text-muted"}>
                      {t("ohs.renewOn")} {formatDate(x.renew_on, intl)}
                    </span>
                  )}
                  <Badge tone={x.status === "issued" ? "brand" : "neutral"}>{t(`ohs.ppeStatus.${x.status}`)}</Badge>
                  {x.status === "issued" && !x.acknowledged && (
                    <SubmitForm action={ppeStep} label={t("ohs.acknowledge")} tone="secondary">
                      <input type="hidden" name="id" value={x.id} />
                      <input type="hidden" name="step" value="acknowledge" />
                    </SubmitForm>
                  )}
                  {x.acknowledged && <Badge tone="success">{t("ohs.acknowledged")}</Badge>}
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
