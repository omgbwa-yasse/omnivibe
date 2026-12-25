import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";
import { me, QUALIFICATION_TONE, qtypes, qualifications } from "@/lib/training";

import { grantQualification, revokeQualification } from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.qualifications") };
}

/** F08–F09 — qualifications with expiry, missing ones against the jobs, external grant, revocation. */
export default async function QualificationsPage({ searchParams }: { searchParams: Promise<{ days?: string }> }) {
  const { days } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, mine, types;
  try {
    [data, mine, types] = await Promise.all([qualifications(entity.id, days), me(entity.id), qtypes(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = mine.rights.manage;
  const emps = manage
    ? await listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] }))
    : { data: [] };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.qualifications") }]}
      />
      <TrainingTabs current="/training/qualifications" rights={mine.rights} />
      <div className="space-y-4 p-4">
        {data.missing.length > 0 && (
          <section aria-labelledby="missing" className="card p-4">
            <h2 id="missing" className="mb-2 text-lg font-semibold">
              {t("training.missingQualifications")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {data.missing.map((m, i) => (
                <li key={i} className="flex gap-3 py-1.5">
                  <span className="font-medium">{m.employee}</span>
                  <span>{m.qualification}</span>
                  {m.blocking && <Badge tone="danger">{t("training.blocking")}</Badge>}
                </li>
              ))}
            </ul>
          </section>
        )}
        <section aria-labelledby="list" className="card p-4">
          <div className="mb-2 flex flex-wrap items-center gap-3">
            <h2 id="list" className="text-lg font-semibold">
              {t("training.tabs.qualifications")}
            </h2>
            <nav className="flex gap-2 text-sm">
              {["", "30", "90"].map((d) => (
                <a
                  key={d}
                  href={d ? `?days=${d}` : "?"}
                  className={`rounded px-2 py-0.5 ${(days ?? "") === d ? "bg-brand-subtle text-brand" : "text-muted"}`}
                >
                  {d ? t("training.dueWithin", { n: d }) : t("training.all")}
                </a>
              ))}
            </nav>
          </div>
          {data.qualifications.length === 0 ? (
            <p className="text-sm text-muted">{t("training.none")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("training.employee")}</th>
                  <th className="p-1.5">{t("training.qualification")}</th>
                  <th className="p-1.5">{t("training.obtainedOn")}</th>
                  <th className="p-1.5">{t("training.expiresOn")}</th>
                  <th className="p-1.5">{t("training.status")}</th>
                  {manage && <th className="p-1.5" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.qualifications.map((q) => (
                  <tr key={q.id}>
                    <td className="p-1.5">{q.employee}</td>
                    <td className="p-1.5">{q.name}</td>
                    <td className="p-1.5">{formatDate(q.obtained_on, intl)}</td>
                    <td className="p-1.5">{q.expires_on ? formatDate(q.expires_on, intl) : t("training.permanent")}</td>
                    <td className="p-1.5">
                      <Badge tone={QUALIFICATION_TONE[q.status] ?? "neutral"}>
                        {t(`training.qstatus.${q.status}`)}
                      </Badge>
                      {q.revoked_reason && <span className="ml-1 text-xs text-muted">{q.revoked_reason}</span>}
                    </td>
                    {manage && (
                      <td className="p-1.5">
                        {q.status !== "revoked" && (
                          <SubmitForm action={revokeQualification} label={t("training.revoke")} tone="secondary">
                            <input type="hidden" name="id" value={q.id} />
                            <Field name="reason" label={t("training.reason")} required className="w-36" />
                          </SubmitForm>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
        {manage && (
          <section aria-labelledby="grant" className="card p-4">
            <h2 id="grant" className="mb-2 text-lg font-semibold">
              {t("training.grantExternal")}
            </h2>
            <SubmitForm action={grantQualification} label={t("training.save")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                picker
                name="employee_id"
                label={t("training.employee")}
                required
                placeholder=""
                options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
              />
              <Select
                name="qtype_id"
                label={t("training.qualification")}
                required
                placeholder=""
                options={types.filter((q) => q.is_active).map((q) => ({ value: q.id, label: q.name }))}
              />
              <Field name="obtained_on" label={t("training.obtainedOn")} type="date" required />
              <Field name="proof" label={t("training.proof")} required className="w-56" />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
