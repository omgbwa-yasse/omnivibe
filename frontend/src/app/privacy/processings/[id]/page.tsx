import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { formatDate, formatDateTime } from "@/lib/labels";
import { LEVELS, privacyRefs, processing, type PrivacyRefs, type ProcessingDetail } from "@/lib/privacy";

import { PrivacyForm } from "../../forms";
import { PrivacyTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.processing") };
}

const TEXTS = [
  "purpose",
  "legitimate_interest",
  "subjects",
  "recipients",
  "processors",
  "transfer_countries",
  "transfer_safeguard",
  "retention",
  "security_measures",
] as const;

/** F02–F04 — one processing activity: its record, its lifecycle, its impact assessment (DPIA). */
export default async function ProcessingPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let p: ProcessingDetail;
  let refs: PrivacyRefs;
  try {
    p = await processing(id);
    refs = await privacyRefs(p.entity_id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => p.allowed_actions.includes(a);
  const d = p.dpia;
  const selected = new Set(p.categories.map((c) => c.id));
  return (
    <>
      <ControlPanel crumbs={[{ label: t("privacy.title"), href: "/privacy" }, { label: `${p.number} · ${p.name}` }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(p.status)}
          steps={flowSteps("processing", String(p.status), (v) => t(`privacy.status.${v}`))}
        />
      </div>
      <PrivacyTabs current="registry" handle={refs.rights.handle || refs.rights.manage} manage={refs.rights.manage} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_24rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">{p.name}</h1>
              {p.sensitive && <Badge tone="danger">{t("privacy.sensitive")}</Badge>}
            </div>
            <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-muted">{t("privacy.form.legalBasis")}</dt>
                <dd>{t(`privacy.basis.${p.legal_basis}`)}</dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.form.owner")}</dt>
                <dd>{[p.unit_name, p.owner_name].filter(Boolean).join(" · ") || "—"}</dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.form.categories")}</dt>
                <dd>{p.categories.map((c) => c.label).join(", ") || "—"}</dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.nextReview")}</dt>
                <dd className={p.review_overdue ? "text-danger" : ""}>
                  {p.next_review_on ? formatDate(p.next_review_on, intl) : "—"}
                </dd>
              </div>
              {TEXTS.map(
                (k) =>
                  p[k] && (
                    <div key={k} className="sm:col-span-2">
                      <dt className="text-muted">{t(`privacy.field.${k}`)}</dt>
                      <dd className="whitespace-pre-line">{p[k]}</dd>
                    </div>
                  ),
              )}
              {p.retired_reason && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.retiredReason")}</dt>
                  <dd>{p.retired_reason}</dd>
                </div>
              )}
            </dl>
            <div className="flex flex-wrap gap-2">
              {can("activate") && (
                <PrivacyForm path={`processings/${p.id}/activate`} label={t("privacy.activate")} primary inline />
              )}
              {can("review") && (
                <PrivacyForm path={`processings/${p.id}/review`} label={t("privacy.markReviewed")} inline />
              )}
            </div>
            {can("retire") && (
              <PrivacyForm
                path={`processings/${p.id}/retire`}
                label={t("privacy.retire")}
                inline
                confirm={t("privacy.confirm")}
              >
                <input
                  name="reason"
                  aria-label={t("privacy.form.reason")}
                  placeholder={t("privacy.form.reason")}
                  className="input h-9 min-w-64 flex-1"
                />
              </PrivacyForm>
            )}
          </div>

          <div className="card flex flex-col gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="flex-1 font-semibold">{t("privacy.dpia.title")}</h2>
              {d && (
                <Badge tone={d.status === "validated" ? "success" : "warning"}>
                  {t(`privacy.dpia.${d.status}`)} · v{d.version}
                </Badge>
              )}
              {!d && (p.dpia_required || p.sensitive) && <Badge tone="danger">{t("privacy.dpia.required")}</Badge>}
            </div>
            {d && (
              <dl className="grid gap-2 text-sm">
                {(["necessity", "risks", "measures"] as const).map(
                  (k) =>
                    d[k] && (
                      <div key={k}>
                        <dt className="text-muted">{t(`privacy.dpia.${k}`)}</dt>
                        <dd className="whitespace-pre-line">{d[k]}</dd>
                      </div>
                    ),
                )}
                {d.residual_risk && (
                  <div>
                    <dt className="text-muted">{t("privacy.dpia.residual")}</dt>
                    <dd>
                      {t(`privacy.level.${d.residual_risk}`)}
                      {d.prior_consultation && ` · ${t("privacy.dpia.consulted")}`}
                    </dd>
                  </div>
                )}
                <div className="text-muted">
                  {d.author}
                  {d.reviewed_by &&
                    ` · ${t("privacy.dpia.reviewedBy", { name: d.reviewed_by, date: formatDateTime(d.reviewed_at!, intl) })}`}
                </div>
                {d.review_note && <p className="text-muted">{d.review_note}</p>}
              </dl>
            )}
            {can("dpia") && (!d || d.status === "draft" || d.status === "validated") && (
              <PrivacyForm path={`processings/${p.id}/dpia`} label={t("privacy.save")} bools={["prior_consultation"]}>
                <TextArea
                  id="dp-n"
                  name="necessity"
                  rows={2}
                  defaultValue={d?.necessity}
                  label={t("privacy.dpia.necessity")}
                />
                <TextArea id="dp-r" name="risks" rows={3} defaultValue={d?.risks} label={t("privacy.dpia.risks")} />
                <TextArea
                  id="dp-m"
                  name="measures"
                  rows={3}
                  defaultValue={d?.measures}
                  label={t("privacy.dpia.measures")}
                />
                <Select
                  id="dp-rr"
                  name="residual_risk"
                  defaultValue={d?.residual_risk}
                  label={t("privacy.dpia.residual")}
                  placeholder="—"
                  options={LEVELS.map((l) => ({ value: l, label: t(`privacy.level.${l}`) }))}
                />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="prior_consultation" defaultChecked={d?.prior_consultation} />
                  {t("privacy.dpia.consulted")}
                </label>
              </PrivacyForm>
            )}
            {can("dpia") && d?.status === "draft" && (
              <PrivacyForm path={`processings/${p.id}/dpia-submit`} label={t("privacy.dpia.submit")} inline />
            )}
            {can("dpia_review") && (
              <div className="flex flex-wrap gap-2">
                <PrivacyForm path={`processings/${p.id}/dpia-review`} label={t("privacy.dpia.validate")} primary inline>
                  <input type="hidden" name="accepted" value="true" />
                </PrivacyForm>
                <PrivacyForm path={`processings/${p.id}/dpia-review`} label={t("privacy.dpia.return")} inline>
                  <input type="hidden" name="accepted" value="false" />
                  <input
                    name="note"
                    aria-label={t("privacy.form.reason")}
                    placeholder={t("privacy.form.reason")}
                    className="input h-9 w-56"
                  />
                </PrivacyForm>
              </div>
            )}
          </div>
        </section>

        {can("update") && (
          <aside className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">{t("privacy.edit")}</h2>
            <PrivacyForm
              path={`processings/${p.id}`}
              method="PATCH"
              label={t("privacy.save")}
              bools={["dpia_required"]}
            >
              <Field id="ep-name" name="name" defaultValue={p.name} label={t("privacy.form.name")} />
              <Select
                id="ep-basis"
                name="legal_basis"
                defaultValue={p.legal_basis}
                label={t("privacy.form.legalBasis")}
                options={refs.legal_bases.map((b) => ({ value: b, label: t(`privacy.basis.${b}`) }))}
              />
              <Select
                id="ep-cats"
                name="category_ids"
                multiple
                defaultValue={[...selected].map(String)}
                label={t("privacy.form.categories")}
                hint={t("privacy.form.multiHint")}
                options={refs.categories
                  .filter((c) => c.is_active || selected.has(c.id))
                  .map((c) => ({ value: c.id, label: c.sensitive ? `${c.label} ⚠` : c.label }))}
              />
              {TEXTS.map((k) => (
                <TextArea
                  key={k}
                  id={`ep-${k}`}
                  name={k}
                  rows={2}
                  defaultValue={p[k]}
                  label={t(`privacy.field.${k}`)}
                />
              ))}
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="dpia_required" defaultChecked={p.dpia_required} />
                {t("privacy.dpia.requiredLabel")}
              </label>
            </PrivacyForm>
          </aside>
        )}
      </div>
    </>
  );
}
