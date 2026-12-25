import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { catalog, ENROLLMENT_TONE, fileUrl, me, NEED_TONE, QUALIFICATION_TONE, SESSION_TONE } from "@/lib/training";

import { requestNeed, selfEnroll } from "./actions";
import { TrainingTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.title") };
}

/** F21 — « Mon espace »: my trainings, certificates, qualifications, skills and gaps, requests, evaluations. */
export default async function MyTrainingPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, cat;
  try {
    [data, cat] = await Promise.all([me(entity.id), catalog(entity.id).catch(() => null)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const e = data.employee;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("training.title") }]} />
      <TrainingTabs current="/training" rights={data.rights} />
      <div className="space-y-4 p-4">
        {data.evaluations.length > 0 && (
          <section aria-labelledby="evals" className="card p-4">
            <h2 id="evals" className="mb-2 text-lg font-semibold">
              {t("training.toEvaluate")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {data.evaluations.map((ev) => (
                <li key={ev.id} className="flex flex-wrap items-center gap-3 py-2">
                  <Badge tone="warning">{t(`training.evalKinds.${ev.kind}`)}</Badge>
                  <span className="font-medium">{ev.course}</span>
                  {ev.kind === "follow_up" && <span>{ev.employee}</span>}
                  <span className="text-muted">{formatDate(ev.due_on, intl)}</span>
                  <Link className="ml-auto text-brand underline" href={`/training/evaluations/${ev.id}`}>
                    {t("training.answer")}
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}
        {!e ? (
          <EmptyState title={t("training.noFile")} />
        ) : (
          <>
            <section aria-labelledby="mine" className="card p-4">
              <h2 id="mine" className="mb-2 text-lg font-semibold">
                {t("training.myTrainings")}
              </h2>
              {(data.enrollments ?? []).length === 0 ? (
                <p className="text-sm text-muted">{t("training.none")}</p>
              ) : (
                <table className="w-full text-sm">
                  <thead className="text-left text-muted">
                    <tr>
                      <th className="p-1.5">{t("training.course")}</th>
                      <th className="p-1.5">{t("training.dates")}</th>
                      <th className="p-1.5">{t("training.status")}</th>
                      <th className="p-1.5 text-right">{t("training.hours")}</th>
                      <th className="p-1.5">{t("training.certificate")}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {data.enrollments!.map((en) => (
                      <tr key={en.id}>
                        <td className="p-1.5">{en.session?.course_name}</td>
                        <td className="p-1.5">
                          {formatDate(en.session?.starts_on, intl)} – {formatDate(en.session?.ends_on, intl)}
                        </td>
                        <td className="p-1.5">
                          <Badge tone={ENROLLMENT_TONE[en.status] ?? "neutral"}>
                            {t(`training.enrollment.${en.status}`)}
                          </Badge>
                        </td>
                        <td className="p-1.5 text-right tabular-nums">{en.hours}</td>
                        <td className="p-1.5">
                          {en.certificate ? (
                            <a
                              className="text-brand underline"
                              href={fileUrl(`training/certificates/${en.certificate.id}`)}
                            >
                              {en.certificate.number}
                            </a>
                          ) : (
                            "—"
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>

            <div className="grid gap-4 md:grid-cols-2">
              <section aria-labelledby="quals" className="card p-4">
                <h2 id="quals" className="mb-2 text-lg font-semibold">
                  {t("training.myQualifications")}
                </h2>
                {(data.qualifications ?? []).length === 0 ? (
                  <p className="text-sm text-muted">{t("training.none")}</p>
                ) : (
                  <ul className="divide-y divide-line text-sm">
                    {data.qualifications!.map((q) => (
                      <li key={q.id} className="flex flex-wrap items-center gap-2 py-1.5">
                        <span className="font-medium">{q.name}</span>
                        <Badge tone={QUALIFICATION_TONE[q.status] ?? "neutral"}>
                          {t(`training.qstatus.${q.status}`)}
                        </Badge>
                        <span className="ml-auto text-muted">
                          {q.expires_on
                            ? `${t("training.expiresOn")} ${formatDate(q.expires_on, intl)}`
                            : t("training.permanent")}
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
              <section aria-labelledby="skills" className="card p-4">
                <h2 id="skills" className="mb-2 text-lg font-semibold">
                  {t("training.mySkills")} {data.gaps?.job ? `— ${data.gaps.job}` : ""}
                </h2>
                {(data.gaps?.skills ?? []).length === 0 && (data.skills ?? []).length === 0 ? (
                  <p className="text-sm text-muted">{t("training.none")}</p>
                ) : (
                  <ul className="divide-y divide-line text-sm">
                    {(data.gaps?.skills ?? []).map((g) => (
                      <li key={g.skill_id} className="flex items-center gap-2 py-1.5">
                        <span>{g.skill}</span>
                        <span className="ml-auto tabular-nums">
                          {g.held} / {g.required}
                        </span>
                        {g.gap > 0 && <Badge tone={g.critical ? "danger" : "warning"}>−{g.gap}</Badge>}
                      </li>
                    ))}
                    {(data.skills ?? [])
                      .filter((x) => !(data.gaps?.skills ?? []).some((g) => g.skill_id === x.skill_id))
                      .map((x) => (
                        <li key={x.skill_id} className="flex items-center gap-2 py-1.5">
                          <span>{x.skill}</span>
                          <span className="ml-auto tabular-nums">{x.level}</span>
                        </li>
                      ))}
                  </ul>
                )}
                {(data.gaps?.missing_qualifications ?? []).length > 0 && (
                  <p className="mt-2 text-sm text-danger-text">
                    {t("training.missingQualifications")} :{" "}
                    {data.gaps!.missing_qualifications.map((m) => m.name).join(", ")}
                  </p>
                )}
              </section>
            </div>

            <section aria-labelledby="req" className="card p-4">
              <h2 id="req" className="mb-2 text-lg font-semibold">
                {t("training.myRequests")}
              </h2>
              <SubmitForm action={requestNeed} label={t("training.request")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <input type="hidden" name="employee_id" value={e.id} />
                <Select
                  name="course_id"
                  label={t("training.course")}
                  required
                  placeholder=""
                  options={(cat?.courses ?? []).filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.name }))}
                />
                <Field name="reason" label={t("training.reason")} className="w-72" />
              </SubmitForm>
              <ul className="mt-3 divide-y divide-line text-sm">
                {(data.needs ?? []).map((n) => (
                  <li key={n.id} className="flex flex-wrap items-center gap-2 py-1.5">
                    <span className="font-medium">{n.course ?? n.skill ?? n.qualification}</span>
                    <Badge tone={NEED_TONE[n.status] ?? "neutral"}>{t(`training.needStatus.${n.status}`)}</Badge>
                    {n.decision_note && <span className="text-muted">{n.decision_note}</span>}
                    <span className="ml-auto text-muted">{formatDate(n.created_at, intl)}</span>
                  </li>
                ))}
              </ul>
            </section>

            {(data.open_sessions ?? []).length > 0 && (
              <section aria-labelledby="open" className="card p-4">
                <h2 id="open" className="mb-2 text-lg font-semibold">
                  {t("training.openSessions")}
                </h2>
                <ul className="divide-y divide-line text-sm">
                  {data.open_sessions!.map((x) => (
                    <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                      <span className="font-medium">{x.course_name}</span>
                      <span>
                        {formatDate(x.starts_on, intl)} – {formatDate(x.ends_on, intl)}
                      </span>
                      <span className="text-muted">{x.place}</span>
                      <Badge tone={SESSION_TONE[x.status]}>
                        {x.registered}/{x.capacity_max}
                      </Badge>
                      {data.self_service && !(data.enrollments ?? []).some((en) => en.session?.id === x.id) && (
                        <span className="ml-auto">
                          <SubmitForm action={selfEnroll} label={t("training.enrollMe")} tone="secondary">
                            <input type="hidden" name="id" value={x.id} />
                            <input type="hidden" name="employee_id" value={e.id} />
                          </SubmitForm>
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {(data.plans ?? []).length > 0 && (
              <section aria-labelledby="dev" className="card p-4">
                <h2 id="dev" className="mb-2 text-lg font-semibold">
                  {t("training.myDevelopment")}
                </h2>
                {data.plans!.map((p) => (
                  <div key={p.id} className="mb-2">
                    <p className="font-medium">{p.title}</p>
                    <ul className="ml-4 list-disc text-sm">
                      {p.actions.map((a) => (
                        <li key={a.id}>
                          {a.label} — {t(`training.actionKinds.${a.kind}`)} · {t(`training.actionStatus.${a.status}`)}
                          {a.due_on ? ` · ${formatDate(a.due_on, intl)}` : ""}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </>
  );
}
