import type { Metadata } from "next";
import Link from "next/link";
import { Picker } from "@/components/picker";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { lists, me, OPENING_TONE, openings, requisitions } from "@/lib/recruitment";

import { createOpening } from "../actions";
import { RecruitmentTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.tabs.openings") };
}

/** F02 — openings visible to the user (recruiter, jury, unit manager); creation from an approved requisition. */
export default async function OpeningsPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const { status } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, home;
  try {
    [rows, home] = await Promise.all([openings(entity.id, status), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [l, approved] = home.rights.manage
    ? await Promise.all([lists(entity.id), requisitions(entity.id, "approved")])
    : [null, []];
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("recruitment.title"), href: "/recruitment" }, { label: t("recruitment.tabs.openings") }]}
      />
      <RecruitmentTabs current="/recruitment/openings" rights={home.rights} />
      <div className="space-y-4 p-4">
        {l && (
          <div className="flex flex-wrap items-center gap-3">
            <p className="text-xs text-muted">{t("recruitment.newOpeningHint")}</p>
            <SubmitForm
              action={createOpening}
              label={t("recruitment.newOpening")}
              className="mt-3 flex flex-wrap items-end gap-3"
            >
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="requisition_id"
                label={t("recruitment.requisition")}
                options={approved.map((r) => ({ value: r.id, label: `${r.number} — ${r.job} (${r.unit})` }))}
                placeholder={t("recruitment.withoutRequisition")}
              />
              <Field name="title" label={t("recruitment.titleField")} />
              <Select
                name="job_id"
                label={t("recruitment.job")}
                options={l.jobs.map((j) => ({ value: j.id, label: j.name }))}
                placeholder=""
              />
              <Select
                name="unit_id"
                label={t("recruitment.unit")}
                options={l.units.map((u) => ({ value: u.id, label: u.name }))}
                placeholder=""
              />
              <Select
                name="template_id"
                label={t("recruitment.pipeline")}
                required
                options={l.pipelines.filter((p) => p.is_active).map((p) => ({ value: p.id, label: p.name }))}
              />
              <Select
                name="scorecard_id"
                label={t("recruitment.scorecard")}
                options={l.scorecards.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.name }))}
              />
              <Field name="deadline" type="date" label={t("recruitment.deadline")} />
              <Field name="location" label={t("recruitment.location")} />
              <label className="flex flex-col text-sm">
                {t("recruitment.panel")}
                <Picker
                  multiple
                  name="panel"
                  options={l.people.map((p) => ({ value: p.id, label: p.name }))}
                  placeholder="—"
                />
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="internal" /> {t("recruitment.internalPublish")}
              </label>
            </SubmitForm>
          </div>
        )}
        <nav className="flex flex-wrap gap-2 text-sm" aria-label={t("recruitment.status")}>
          {["", "published", "draft", "paused", "filled", "cancelled"].map((st) => (
            <a
              key={st}
              href={st ? `?status=${st}` : "?"}
              className={`rounded px-2 py-0.5 ${status === st || (!status && !st) ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {st ? t(`recruitment.openingStatus.${st}`) : t("recruitment.all")}
            </a>
          ))}
        </nav>
        {rows.length === 0 ? (
          <EmptyState title={t("recruitment.noOpening")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-2">{t("recruitment.number")}</th>
                  <th className="p-2">{t("recruitment.titleField")}</th>
                  <th className="p-2">{t("recruitment.unit")}</th>
                  <th className="p-2">{t("recruitment.deadline")}</th>
                  <th className="p-2 text-right">{t("recruitment.applications")}</th>
                  <th className="p-2 text-right">{t("recruitment.hired")}</th>
                  <th className="p-2">{t("recruitment.status")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((o) => (
                  <tr key={o.id}>
                    <td className="p-2">{o.number}</td>
                    <td className="p-2">
                      <Link className="text-brand underline" href={`/recruitment/openings/${o.id}`}>
                        {o.title}
                      </Link>
                      {o.internal && <span className="ml-2 text-xs text-muted">{t("recruitment.internal")}</span>}
                    </td>
                    <td className="p-2">{o.unit}</td>
                    <td className="p-2">{o.deadline ? formatDate(o.deadline, intl) : "—"}</td>
                    <td className="p-2 text-right">{o.open_applications}</td>
                    <td className="p-2 text-right">
                      {o.hired}/{o.headcount}
                    </td>
                    <td className="p-2">
                      <Badge tone={OPENING_TONE[o.status]}>{o.status_label}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
