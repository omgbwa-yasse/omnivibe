import type { Metadata } from "next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import {
  privacyRefs,
  privacyReport,
  type BreachesReport,
  type PrivacyRefs,
  type RegistryReport,
  type RequestsReport,
} from "@/lib/privacy";

import { PrivacyForm } from "../forms";
import { PrivacyTabs } from "../tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.tabs.settings") };
}

type Search = { start?: string; end?: string };

/** R01–R03 reports and the data categories (reference list, RG03 sensitive flag). */
export default async function PrivacySettingsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  let refs: PrivacyRefs;
  let reg: RegistryReport | null = null;
  let req: RequestsReport | null = null;
  let br: BreachesReport | null = null;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await privacyRefs(entity.id);
    if (refs.rights.report)
      [reg, req, br] = await Promise.all([
        privacyReport<RegistryReport>("registry", entity.id),
        privacyReport<RequestsReport>("requests", entity.id, sp.start, sp.end),
        privacyReport<BreachesReport>("breaches", entity.id, sp.start, sp.end),
      ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const stat = (label: string, value: number | string, warn = false) => (
    <div className="rounded-lg border border-line p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className={`text-xl font-semibold ${warn ? "text-danger" : ""}`}>{value}</p>
    </div>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: t("privacy.title"), href: "/privacy" }, { label: t("privacy.tabs.settings") }]} />
      <PrivacyTabs current="settings" handle={r.handle || r.manage} manage={r.manage || r.report} />
      <div className="flex flex-col gap-4 p-4">
        {reg && req && br && (
          <section className="card flex flex-col gap-4 p-4">
            <div className="flex flex-wrap items-end gap-3">
              <h2 className="flex-1 font-semibold">{t("privacy.reports.title")}</h2>
              <form method="get" className="flex flex-wrap items-end gap-2">
                <Field
                  id="rp-start"
                  name="start"
                  type="date"
                  defaultValue={sp.start}
                  label={t("privacy.reports.start")}
                />
                <Field id="rp-end" name="end" type="date" defaultValue={sp.end} label={t("privacy.reports.end")} />
                <ConfirmButton className="btn-secondary h-9 text-sm">{t("privacy.reports.apply")}</ConfirmButton>
              </form>
            </div>
            <h3 className="text-sm font-medium">{t("privacy.reports.registry")}</h3>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
              {stat(t("privacy.reports.active"), reg.active)}
              {stat(t("privacy.reports.draft"), reg.draft)}
              {stat(t("privacy.reports.sensitive"), reg.sensitive)}
              {stat(t("privacy.reports.transfers"), reg.transfers)}
              {stat(t("privacy.reports.reviewOverdue"), reg.review_overdue, reg.review_overdue > 0)}
              {stat(t("privacy.reports.dpiaMissing"), reg.dpia_missing, reg.dpia_missing > 0)}
            </div>
            <h3 className="text-sm font-medium">{t("privacy.reports.requests")}</h3>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-6">
              {stat(t("privacy.reports.received"), req.received)}
              {stat(t("privacy.reports.open"), req.open)}
              {stat(t("privacy.reports.overdue"), req.overdue, req.overdue > 0)}
              {stat(t("privacy.reports.answered"), req.answered)}
              {stat(t("privacy.reports.onTime"), `${req.on_time_rate} %`)}
              {stat(t("privacy.reports.averageDays"), req.average_days)}
            </div>
            <h3 className="text-sm font-medium">{t("privacy.reports.breaches")}</h3>
            <div className="grid gap-2 sm:grid-cols-3 lg:grid-cols-5">
              {stat(t("privacy.reports.total"), br.total)}
              {stat(t("privacy.reports.open"), br.open)}
              {stat(t("privacy.reports.notifiable"), br.notifiable)}
              {stat(t("privacy.reports.notified"), br.notified)}
              {stat(t("privacy.reports.onTime"), `${br.on_time_rate} %`)}
            </div>
          </section>
        )}

        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-semibold">{t("privacy.categories.title")}</h2>
          <ul className="divide-y divide-line">
            {refs.categories.map((c) => (
              <li key={c.id} className="py-2">
                {r.manage ? (
                  <DialogSlot label={t("privacy.edit")} icon={false} tone="secondary">
                    <PrivacyForm path="categories" label={t("privacy.save")} inline bools={["sensitive", "is_active"]}>
                      <input type="hidden" name="entity_id" value={entityId} />
                      <input type="hidden" name="code" value={c.code} />
                      <code className="w-36 text-xs text-muted">{c.code}</code>
                      <input
                        name="labels.fr"
                        defaultValue={c.labels.fr}
                        aria-label={t("privacy.categories.labelFr")}
                        className="input h-9 w-56"
                      />
                      <input
                        name="labels.en"
                        defaultValue={c.labels.en}
                        aria-label={t("privacy.categories.labelEn")}
                        className="input h-9 w-56"
                      />
                      <label className="flex items-center gap-1 text-sm">
                        <input type="checkbox" name="sensitive" defaultChecked={c.sensitive} />
                        {t("privacy.sensitive")}
                      </label>
                      <label className="flex items-center gap-1 text-sm">
                        <input type="checkbox" name="is_active" defaultChecked={c.is_active} />
                        {t("privacy.categories.active")}
                      </label>
                    </PrivacyForm>
                  </DialogSlot>
                ) : (
                  <div className="flex gap-2 text-sm">
                    {c.label}
                    {c.sensitive && <Badge tone="danger">{t("privacy.sensitive")}</Badge>}
                  </div>
                )}
              </li>
            ))}
          </ul>
          {r.manage && (
            <>
              <h3 className="text-sm font-medium">{t("privacy.categories.new")}</h3>
              <PrivacyForm path="categories" label={t("privacy.create")} inline bools={["sensitive", "is_active"]}>
                <input type="hidden" name="entity_id" value={entityId} />
                <input type="hidden" name="is_active" value="true" />
                <input
                  name="code"
                  aria-label={t("privacy.categories.code")}
                  placeholder={t("privacy.categories.code")}
                  className="input h-9 w-36"
                />
                <input
                  name="labels.fr"
                  aria-label={t("privacy.categories.labelFr")}
                  placeholder={t("privacy.categories.labelFr")}
                  className="input h-9 w-56"
                />
                <input
                  name="labels.en"
                  aria-label={t("privacy.categories.labelEn")}
                  placeholder={t("privacy.categories.labelEn")}
                  className="input h-9 w-56"
                />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="sensitive" />
                  {t("privacy.sensitive")}
                </label>
              </PrivacyForm>
            </>
          )}
        </section>
      </div>
    </>
  );
}
