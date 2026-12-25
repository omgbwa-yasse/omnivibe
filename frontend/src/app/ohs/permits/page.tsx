import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDateTime } from "@/lib/labels";
import { me, permits, PERMIT_TONE, references } from "@/lib/ohs";

import { permitStep, requestPermit } from "../actions";
import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.permits") };
}

/** F11 — work permits: request, approval by someone else with every precaution and the workers' qualifications. */
export default async function PermitsPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const { status = "" } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine, refs;
  try {
    [rows, mine, refs] = await Promise.all([
      permits(entity.id, status || undefined),
      me(entity.id),
      references(entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const emps = await listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] }));
  const sites = refs.sites.filter((s) => s.is_active);
  const hidden = (id: string, step: string) => (
    <>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="step" value={step} />
    </>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.permits") }]} />
      <OhsTabs current="/ohs/permits" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <nav className="flex flex-wrap gap-2 text-sm">
          {["", "requested", "approved", "closed", "expired", "rejected", "cancelled"].map((x) => (
            <a
              key={x || "all"}
              href={x ? `?status=${x}` : "?"}
              className={`rounded px-2 py-0.5 ${status === x ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {x ? t(`ohs.permitStatus.${x}`) : t("ohs.all")}
            </a>
          ))}
        </nav>
        {rows.length === 0 && <p className="text-sm text-muted">{t("ohs.none")}</p>}
        {rows.map((p) => (
          <section key={p.id} className="card p-4 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold">
                <span className="font-mono">{p.number}</span> — {p.type}
              </h2>
              <Badge tone={PERMIT_TONE[p.status] ?? "neutral"}>{t(`ohs.permitStatus.${p.status}`)}</Badge>
              <span className="ml-auto text-muted">
                {formatDateTime(p.valid_from, intl)} → {formatDateTime(p.valid_to, intl)}
              </span>
            </div>
            <p className="mt-1">{p.work}</p>
            <p className="text-muted">
              {[p.site, p.zone].filter(Boolean).join(" / ")} · {[...p.workers, p.contractor].filter(Boolean).join(", ")}
            </p>
            <p className="text-muted">
              {t("ohs.requestedBy")} {p.requested_by}
              {p.approved_by && ` · ${t("ohs.approvedBy")} ${p.approved_by}`}
              {p.note && ` · ${p.note}`}
            </p>
            {p.missing.length > 0 && (
              <p className="mt-1 text-danger-text">
                {t("ohs.missingQualifications")} :{" "}
                {p.missing.map((m) => `${m.employee} (${m.qualification})`).join(", ")}
              </p>
            )}
            <div className="mt-2 flex flex-wrap gap-2">
              {p.allowed_actions.includes("approve") && (
                <SubmitForm action={permitStep} label={t("ohs.approve")}>
                  {hidden(p.id, "approve")}
                  <fieldset className="space-y-1">
                    <legend className="font-medium">{t("ohs.precautions")}</legend>
                    {p.checklist.map((c) => (
                      <label key={c} className="flex items-center gap-2">
                        <input type="checkbox" name="precautions" value={c} required /> {c}
                      </label>
                    ))}
                  </fieldset>
                </SubmitForm>
              )}
              {p.allowed_actions.includes("reject") && (
                <SubmitForm action={permitStep} label={t("ohs.reject")} tone="secondary">
                  {hidden(p.id, "reject")}
                  <Field name="reason" label={t("ohs.reason")} required />
                </SubmitForm>
              )}
              {p.allowed_actions.includes("close") && (
                <SubmitForm action={permitStep} label={t("ohs.closePermit")} tone="secondary">
                  {hidden(p.id, "close")}
                  <Field name="note" label={t("ohs.note")} />
                </SubmitForm>
              )}
              {p.allowed_actions.includes("cancel") && (
                <SubmitForm action={permitStep} label={t("ohs.cancel")} tone="secondary">
                  {hidden(p.id, "cancel")}
                </SubmitForm>
              )}
            </div>
          </section>
        ))}

        {mine.rights.view && sites.length > 0 && (
          <section aria-labelledby="request" className="card p-4">
            <h2 id="request" className="mb-2 text-lg font-semibold">
              {t("ohs.requestPermit")}
            </h2>
            <SubmitForm action={requestPermit} label={t("ohs.request")} inline>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="ptype_id"
                label={t("ohs.permitType")}
                required
                placeholder=""
                options={refs.permit_types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
              />
              <Select
                name="site_id"
                label={t("ohs.site")}
                required
                placeholder=""
                options={sites.map((s) => ({ value: s.id, label: s.name }))}
              />
              <Field name="valid_from" label={t("ohs.validFrom")} type="datetime-local" required />
              <Field name="valid_to" label={t("ohs.validTo")} type="datetime-local" required />
              <TextArea name="work" label={t("ohs.work")} required className="w-full" rows={2} />
              <Select
                picker
                name="worker_ids"
                label={t("ohs.workers")}
                multiple
                options={emps.data.map((e) => ({ value: e.id, label: e.full_name }))}
                hint={t("ohs.workersHint")}
              />
              <Field name="contractor" label={t("ohs.contractor")} />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
