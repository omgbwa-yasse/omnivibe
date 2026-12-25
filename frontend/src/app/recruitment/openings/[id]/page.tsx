import type { Metadata } from "next";
import Link from "next/link";
import { Picker } from "@/components/picker";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { lists, me, openingDetail } from "@/lib/recruitment";

import { addApplication, bulkApplications, importApplications, openingAction, updateOpening } from "../../actions";
import { RecruitmentTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.pipelineTitle") };
}

const NEXT: Record<string, string[]> = {
  draft: ["publish", "cancel"],
  published: ["pause", "fill", "cancel"],
  paused: ["publish", "fill", "cancel"],
};

/** F02, F07–F09 — one opening: Kanban by stage, entry, CSV import, bulk moves and rejections. */
export default async function OpeningPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ closed?: string }>;
}) {
  const { id } = await params;
  const { closed } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let o, home, l;
  try {
    [o, home, l] = await Promise.all([openingDetail(id, closed === "1"), me(entity.id), lists(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = o.can_manage;
  const live = ["draft", "published", "paused"].includes(o.status);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("recruitment.title"), href: "/recruitment" },
          { label: t("recruitment.tabs.openings"), href: "/recruitment/openings" },
          { label: o.number },
        ]}
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(o.status)}
          steps={flowSteps("opening", String(o.status), (v) => t(`recruitment.openingStatus.${v}`))}
        />
      </div>
      <RecruitmentTabs current="/recruitment/openings" rights={home.rights} />
      <div className="space-y-4 p-4">
        <section className="card space-y-2 p-4" aria-labelledby="op">
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="op" className="text-lg font-semibold">
              {o.number} — {o.title}
            </h2>
            <span className="text-sm text-muted">
              {o.unit} · {o.job} · {o.hired}/{o.headcount} · {o.deadline ? formatDate(o.deadline, intl) : "—"}
              {o.internal ? ` · ${t("recruitment.internal")}` : ""}
            </span>
            {manage && (
              <span className="ml-auto flex flex-wrap gap-2">
                {(NEXT[o.status] ?? []).map((a) => (
                  <SubmitForm
                    key={a}
                    action={openingAction}
                    label={t(`recruitment.openingActions.${a}`)}
                    tone={a === "publish" ? "primary" : "secondary"}
                  >
                    <input type="hidden" name="id" value={o.id} />
                    <input type="hidden" name="action" value={a} />
                  </SubmitForm>
                ))}
              </span>
            )}
          </div>
          <p className="text-sm text-muted">
            {t("recruitment.panel")} : {o.panel.map((p) => p.name).join(", ") || "—"} · {t("recruitment.recruiter")} :{" "}
            {o.recruiter ?? "—"}
          </p>
          {manage && live && (
            <div>
              <SubmitForm
                action={updateOpening}
                label={t("recruitment.editOpening")}
                className="mt-2 flex flex-wrap items-end gap-3"
              >
                <input type="hidden" name="id" value={o.id} />
                <Field name="title" label={t("recruitment.titleField")} defaultValue={o.title} required />
                <Field name="location" label={t("recruitment.location")} defaultValue={o.location} />
                <Field name="deadline" type="date" label={t("recruitment.deadline")} defaultValue={o.deadline ?? ""} />
                <Field
                  name="headcount"
                  type="number"
                  min={1}
                  label={t("recruitment.headcount")}
                  defaultValue={o.headcount}
                  className="w-24"
                />
                <Field name="salary_shown" label={t("recruitment.salaryShown")} defaultValue={o.salary_shown} />
                <Select
                  name="scorecard_id"
                  label={t("recruitment.scorecard")}
                  defaultValue={o.scorecard_id ?? ""}
                  options={l.scorecards.map((c) => ({ value: c.id, label: c.name }))}
                  placeholder=""
                />
                <label className="flex flex-col text-sm">
                  {t("recruitment.panel")}
                  <Picker
                    multiple
                    name="panel"
                    options={l.people.map((p) => ({ value: p.id, label: p.name }))}
                    defaultValue={o.panel.map((p) => String(p.id))}
                    defaultLabels={Object.fromEntries(o.panel.map((p) => [String(p.id), p.name]))}
                    placeholder="—"
                  />
                </label>
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="internal" defaultChecked={o.internal} />{" "}
                  {t("recruitment.internalPublish")}
                </label>
                <TextArea
                  name="description"
                  label={t("recruitment.description")}
                  defaultValue={o.description}
                  className="w-full"
                />
                <TextArea name="profile" label={t("recruitment.profile")} defaultValue={o.profile} className="w-full" />
              </SubmitForm>
            </div>
          )}
        </section>

        {manage && ["published", "paused"].includes(o.status) && (
          <section className="flex flex-wrap items-center gap-3" aria-label={t("recruitment.addApplication")}>
            <div>
              <SubmitForm action={addApplication} label={t("recruitment.addApplication")}>
                <input type="hidden" name="id" value={o.id} />
                <Field name="last_name" label={t("recruitment.lastName")} required />
                <Field name="first_names" label={t("recruitment.firstNames")} />
                <Field name="email" type="email" label={t("recruitment.email")} />
                <Field name="phone" label={t("recruitment.phone")} />
                <Select
                  name="source_id"
                  label={t("recruitment.source")}
                  options={l.sources.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
                  placeholder=""
                />
                <Field
                  name="confirm_not_duplicate"
                  label={t("recruitment.confirmDuplicate")}
                  hint={t("recruitment.confirmDuplicateHint")}
                />
              </SubmitForm>
            </div>
            <div>
              <SubmitForm action={importApplications} label={t("recruitment.importCsv")} tone="secondary">
                <p className="text-xs text-muted">{t("recruitment.importHint")}</p>
                <input type="hidden" name="id" value={o.id} />
                <input type="file" name="file" accept=".csv,text/csv" className="text-sm" />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="confirm" /> {t("recruitment.importConfirm")}
                </label>
              </SubmitForm>
            </div>
          </section>
        )}

        <section aria-labelledby="board" className="space-y-2">
          <div className="flex items-center gap-3">
            <h2 id="board" className="font-semibold">
              {t("recruitment.pipelineTitle")}
            </h2>
            <a className="text-sm text-brand underline" href={closed === "1" ? "?" : "?closed=1"}>
              {closed === "1" ? t("recruitment.hideClosed") : t("recruitment.showClosed")}
            </a>
          </div>
          <SubmitForm
            action={bulkApplications}
            label={t("recruitment.applyToSelection")}
            className="flex flex-col gap-3"
          >
            <input type="hidden" name="entity_id" value={entity.id} />
            <div className="flex gap-3 overflow-x-auto pb-2">
              {o.stages.map((st) => {
                const cards = o.applications.filter((a) => a.stage_id === st.id);
                return (
                  <div key={st.id} className="w-60 shrink-0 rounded-md border border-line bg-surface p-2">
                    <h3 className="mb-2 flex justify-between text-sm font-semibold">
                      <span>{st.name}</span>
                      <span className="text-muted">{cards.length}</span>
                    </h3>
                    <ul className="space-y-2">
                      {cards.map((a) => (
                        <li key={a.id} className="rounded border border-line bg-bg p-2 text-sm">
                          <div className="flex items-start gap-2">
                            {manage && a.status === "open" && (
                              <input
                                type="checkbox"
                                name="ids"
                                value={a.id}
                                aria-label={a.candidate}
                                className="mt-1"
                              />
                            )}
                            <div>
                              <Link
                                className="font-medium text-brand underline"
                                href={`/recruitment/applications/${a.id}`}
                              >
                                {a.candidate}
                              </Link>
                              <div className="text-xs text-muted">
                                {a.source ?? "—"}
                                {a.internal ? ` · ${t("recruitment.internal")}` : ""}
                                {a.status !== "open" ? ` · ${a.status_label}` : ""}
                              </div>
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>
                );
              })}
            </div>
            {manage && (
              <div className="flex flex-wrap items-end gap-3">
                <Select
                  name="action"
                  label={t("recruitment.bulkAction")}
                  options={[
                    { value: "move", label: t("recruitment.move") },
                    { value: "reject", label: t("recruitment.reject") },
                  ]}
                />
                <Select
                  name="stage_id"
                  label={t("recruitment.toStage")}
                  options={o.stages
                    .filter((s) => !["offer", "hired"].includes(s.role))
                    .map((s) => ({ value: s.id, label: s.name }))}
                  placeholder=""
                />
                <Select
                  name="reason_id"
                  label={t("recruitment.rejectionReason")}
                  options={l.rejections.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
                  placeholder=""
                />
                <Select
                  name="template_id"
                  label={t("recruitment.messageTemplate")}
                  options={l.templates.map((x) => ({ value: x.id, label: x.name }))}
                  placeholder=""
                />
              </div>
            )}
          </SubmitForm>
        </section>
      </div>
    </>
  );
}
