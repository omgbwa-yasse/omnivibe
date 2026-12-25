import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, today } from "@/lib/labels";
import { hazards, me, references } from "@/lib/ohs";

import { hazardStep, saveHazard } from "../actions";
import { Files } from "../files";
import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.risks") };
}

const LEVELS = [1, 2, 3, 4];

/** F02–F03 — the risk register (document unique): severity × probability, measures, residual risk, review. */
export default async function RisksPage({ searchParams }: { searchParams: Promise<{ site?: string }> }) {
  const { site } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine, refs;
  try {
    [rows, mine, refs] = await Promise.all([hazards(entity.id, site), me(entity.id), references(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = mine.rights.manage;
  const sites = refs.sites.filter((s) => s.is_active);
  const zones = sites.flatMap((s) =>
    s.zones.filter((z) => z.is_active).map((z) => ({ value: z.id, label: `${s.name} / ${z.name}` })),
  );
  const levels = (k: string) => LEVELS.map((n) => ({ value: n, label: `${n} — ${t(`ohs.${k}.${n}`)}` }));
  const exportHref = `/ohs/file?path=ohs/hazards/export&entity=${entity.id}${site ? `&site=${site}` : ""}`;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.risks") }]}
        actions={
          <span className="flex gap-2">
            <AddonLink addon="ohs_maintenance" href="/ohs/maintenance" label="Maintenance" />
            <a
              href={exportHref.replace("hazards/export", "hazards/pdf")}
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary"
            >
              {t("ohs.registerPdf")}
            </a>
            <a href={exportHref} className="btn btn-secondary">
              {t("ohs.exportRegister")}
            </a>
          </span>
        }
      />
      <OhsTabs current="/ohs/risks" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <nav className="flex flex-wrap gap-2 text-sm" aria-label={t("ohs.site")}>
          {[{ id: "", name: t("ohs.allSites") }, ...sites].map((s) => (
            <a
              key={s.id || "all"}
              href={s.id ? `?site=${s.id}` : "?"}
              className={`rounded px-2 py-0.5 ${(site ?? "") === s.id ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {s.name}
            </a>
          ))}
        </nav>
        <p className="text-sm text-muted">{t("ohs.registerHint")}</p>
        <section className="card overflow-x-auto p-2">
          {rows.length === 0 ? (
            <p className="p-3 text-sm text-muted">{t("ohs.noHazard")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("ohs.workUnit")}</th>
                  <th className="p-1.5">{t("ohs.hazard")}</th>
                  <th className="p-1.5">{t("ohs.gxp")}</th>
                  <th className="p-1.5">{t("ohs.measures")}</th>
                  <th className="p-1.5">{t("ohs.residual")}</th>
                  <th className="p-1.5">{t("ohs.reviewDue")}</th>
                  {manage && <th className="p-1.5" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-line align-top">
                {rows.map((h) => (
                  <tr key={h.id}>
                    <td className="p-1.5">
                      <div className="font-medium">{h.activity}</div>
                      <div className="text-xs text-muted">{[h.site, h.zone].filter(Boolean).join(" / ")}</div>
                      <div className="text-xs text-muted">
                        {h.category} · {t("ohs.exposedN", { n: h.exposed })}
                      </div>
                    </td>
                    <td className="max-w-xs p-1.5">
                      {h.description}
                      {(h.attachments.length > 0 || manage) && (
                        <div className="mt-1">
                          <Files
                            kind="hazards"
                            targetId={h.id}
                            files={h.attachments}
                            canAdd={manage}
                            canRemove={manage}
                          />
                        </div>
                      )}
                    </td>
                    <td className="p-1.5">
                      <Badge tone={h.score >= 9 ? "danger" : h.score >= 4 ? "warning" : "success"}>
                        {h.severity}×{h.probability} = {h.score}
                      </Badge>
                    </td>
                    <td className="max-w-xs p-1.5">
                      {h.existing_measures || "—"}
                      {h.open_actions > 0 && (
                        <div className="text-xs text-brand">{t("ohs.openActionsN", { n: h.open_actions })}</div>
                      )}
                    </td>
                    <td className="p-1.5">
                      {h.residual_score ?? "—"}
                      {h.needs_action && (
                        <div>
                          <Badge tone="danger">{t("ohs.needsAction")}</Badge>
                        </div>
                      )}
                    </td>
                    <td className={`p-1.5 ${h.review_overdue ? "text-danger-text" : ""}`}>
                      {formatDate(h.review_due, intl)}
                    </td>
                    {manage && (
                      <td className="space-y-1 p-1.5">
                        <SubmitForm action={hazardStep} label={t("ohs.addAction")} tone="secondary">
                          <input type="hidden" name="id" value={h.id} />
                          <input type="hidden" name="step" value="action" />
                          <Field name="title" label={t("ohs.action")} required className="w-64" />
                          <Field name="due_on" label={t("ohs.dueOn")} type="date" min={today()} />
                        </SubmitForm>
                        <SubmitForm action={saveHazard} label={t("ohs.reassess")} tone="secondary">
                          <input type="hidden" name="id" value={h.id} />
                          <input type="hidden" name="entity_id" value={entity.id} />
                          <Select
                            name="severity"
                            label={t("ohs.severity")}
                            required
                            options={levels("sev")}
                            defaultValue={h.severity}
                          />
                          <Select
                            name="probability"
                            label={t("ohs.probability")}
                            required
                            options={levels("prob")}
                            defaultValue={h.probability}
                          />
                          <TextArea
                            name="existing_measures"
                            label={t("ohs.measures")}
                            defaultValue={h.existing_measures}
                            className="w-full"
                            rows={2}
                          />
                          <Select
                            name="residual_severity"
                            label={t("ohs.residualSeverity")}
                            placeholder=""
                            options={levels("sev")}
                          />
                          <Select
                            name="residual_probability"
                            label={t("ohs.residualProbability")}
                            placeholder=""
                            options={levels("prob")}
                          />
                        </SubmitForm>
                        <SubmitForm
                          action={hazardStep}
                          label={t("ohs.archive")}
                          tone="secondary"
                          confirm={t("ohs.archiveConfirm")}
                        >
                          <input type="hidden" name="id" value={h.id} />
                          <input type="hidden" name="step" value="archive" />
                        </SubmitForm>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {manage && sites.length > 0 && (
          <section aria-labelledby="new" className="card p-4">
            <h2 id="new" className="mb-2 text-lg font-semibold">
              {t("ohs.newHazard")}
            </h2>
            <SubmitForm action={saveHazard} label={t("ohs.save")} inline>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="site_id"
                label={t("ohs.site")}
                required
                placeholder=""
                options={sites.map((s) => ({ value: s.id, label: s.name }))}
              />
              {zones.length > 0 && <Select name="zone_id" label={t("ohs.zone")} placeholder="" options={zones} />}
              <Select
                name="category_id"
                label={t("ohs.category")}
                required
                placeholder=""
                options={refs.categories.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.name }))}
              />
              <Field name="activity" label={t("ohs.workUnit")} required className="w-72" />
              <Field name="exposed" label={t("ohs.exposed")} type="number" min={0} className="w-28" />
              <TextArea name="description" label={t("ohs.hazard")} required className="w-full" rows={2} />
              <Select name="severity" label={t("ohs.severity")} required placeholder="" options={levels("sev")} />
              <Select
                name="probability"
                label={t("ohs.probability")}
                required
                placeholder=""
                options={levels("prob")}
              />
              <TextArea name="existing_measures" label={t("ohs.measures")} className="w-full" rows={2} />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
