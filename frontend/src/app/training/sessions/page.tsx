import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";
import { catalog, ENROLLMENT_TONE, fileUrl, me, sessionDetail, sessions, SESSION_TONE } from "@/lib/training";

import { addCost, createSession, enroll, enrollmentAction, saveAttendance, sessionAction } from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.sessions") };
}

const NEXT: Record<string, string[]> = {
  draft: ["open", "confirm", "cancel"],
  open: ["confirm", "held", "close", "cancel"],
  confirmed: ["held", "close", "cancel"],
  held: ["close"],
};
const NATURES = ["tuition", "travel", "lodging", "room", "other"];

/** F13–F16 — sessions: creation, enrolments, attendance by half-day, closing, costs. */
export default async function SessionsPage({
  searchParams,
}: {
  searchParams: Promise<{ id?: string; status?: string }>;
}) {
  const { id, status } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let list, mine, detail;
  try {
    [list, mine, detail] = await Promise.all([
      sessions(entity.id, { status }),
      me(entity.id),
      id ? sessionDetail(id) : Promise.resolve(null),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [cat, emps] = list.manage
    ? await Promise.all([
        catalog(entity.id).catch(() => null),
        listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
      ])
    : [null, { data: [] }];
  const editable = detail && !["closed", "cancelled"].includes(detail.status);
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.sessions") }]}
      />
      <TrainingTabs current="/training/sessions" rights={mine.rights} />
      <div className="space-y-4 p-4">
        {detail && (
          <section aria-labelledby="detail" className="card space-y-3 p-4">
            <div className="flex flex-wrap items-center gap-3">
              <h2 id="detail" className="text-lg font-semibold">
                {detail.number} — {detail.course.name}
              </h2>
              <Badge tone={SESSION_TONE[detail.status]}>{t(`training.sessionStatus.${detail.status}`)}</Badge>
              <span className="text-sm text-muted">
                {formatDate(detail.starts_on, intl)} – {formatDate(detail.ends_on, intl)} · {detail.place || "—"} ·{" "}
                {detail.registered}/{detail.capacity_max}
                {detail.waitlisted ? ` (+${detail.waitlisted})` : ""}
              </span>
              <span className="ml-auto flex gap-3 text-sm">
                <a className="text-brand underline" href={fileUrl(`training/sessions/${detail.id}`, "pdf")}>
                  {t("training.attendanceSheet")}
                </a>
                <a className="text-brand underline" href={fileUrl(`training/sessions/${detail.id}`, "ics")}>
                  iCalendar
                </a>
              </span>
            </div>
            {detail.cancel_reason && <p className="text-sm text-danger-text">{detail.cancel_reason}</p>}
            {detail.manage && (NEXT[detail.status] ?? []).length > 0 && (
              <div className="flex flex-wrap items-end gap-2">
                {(NEXT[detail.status] ?? [])
                  .filter((a) => a !== "cancel")
                  .map((a) => (
                    <SubmitForm
                      key={a}
                      action={sessionAction}
                      label={t(`training.sessionActions.${a}`)}
                      tone={a === "close" ? "primary" : "secondary"}
                    >
                      <input type="hidden" name="id" value={detail.id} />
                      <input type="hidden" name="action" value={a} />
                    </SubmitForm>
                  ))}
                {(NEXT[detail.status] ?? []).includes("cancel") && (
                  <SubmitForm action={sessionAction} label={t("training.sessionActions.cancel")} tone="secondary">
                    <input type="hidden" name="id" value={detail.id} />
                    <input type="hidden" name="action" value="cancel" />
                    <Field name="reason" label={t("training.reason")} required className="w-56" />
                  </SubmitForm>
                )}
              </div>
            )}
            {detail.status !== "closed" && <p className="text-xs text-muted">{t("training.closeHint")}</p>}

            <h3 className="font-semibold">{t("training.participants")}</h3>
            {detail.enrollments.length === 0 ? (
              <p className="text-sm text-muted">{t("training.none")}</p>
            ) : (
              <SubmitForm action={saveAttendance} label={t("training.saveAttendance")} className="flex flex-col gap-2">
                <input type="hidden" name="id" value={detail.id} />
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-muted">
                      <tr>
                        <th className="p-1.5">{t("training.employee")}</th>
                        <th className="p-1.5">{t("training.status")}</th>
                        {detail.slots.map((sl) => (
                          <th key={sl.id} className="p-1 text-xs">
                            {formatDate(sl.date, intl)} {t(`training.parts.${sl.part}`)}
                          </th>
                        ))}
                        <th className="p-1.5 text-right">%</th>
                        <th className="p-1.5">{t("training.certificate")}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {detail.enrollments.map((en) => (
                        <tr key={en.id}>
                          <td className="p-1.5">
                            {en.employee} <span className="text-muted">({en.number})</span>
                          </td>
                          <td className="p-1.5">
                            <Badge tone={ENROLLMENT_TONE[en.status] ?? "neutral"}>
                              {t(`training.enrollment.${en.status}`)}
                            </Badge>
                          </td>
                          {detail.slots.map((sl) => (
                            <td key={sl.id} className="p-1">
                              {en.status === "registered" && editable && detail.status !== "draft" ? (
                                <select
                                  name={`a_${en.id}_${sl.id}`}
                                  defaultValue={en.attendance?.[sl.id] ?? ""}
                                  aria-label={`${en.employee} ${sl.date} ${sl.part}`}
                                  className="input h-8 px-1 text-sm"
                                >
                                  <option value="" />
                                  <option value="present">{t("training.presence.present")}</option>
                                  <option value="absent">{t("training.presence.absent")}</option>
                                  <option value="excused">{t("training.presence.excused")}</option>
                                </select>
                              ) : (
                                <span className="text-xs">
                                  {en.attendance?.[sl.id] ? t(`training.presence.${en.attendance[sl.id]}`) : ""}
                                </span>
                              )}
                            </td>
                          ))}
                          <td className="p-1.5 text-right tabular-nums">{en.attendance_rate ?? ""}</td>
                          <td className="p-1.5">
                            {en.certificate ? (
                              <a
                                className="text-brand underline"
                                href={fileUrl(`training/certificates/${en.certificate.id}`)}
                              >
                                {en.certificate.number}
                              </a>
                            ) : (
                              ""
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </SubmitForm>
            )}
            {detail.manage && editable && (
              <div className="flex flex-wrap gap-6">
                <SubmitForm action={enroll} label={t("training.enroll")}>
                  <input type="hidden" name="id" value={detail.id} />
                  <Select
                    picker
                    name="employee_ids"
                    label={t("training.employees")}
                    multiple
                    required
                    className="w-72"
                    options={emps.data.map((x) => ({ value: x.id, label: `${x.full_name} (${x.number})` }))}
                  />
                </SubmitForm>
                <div className="space-y-2">
                  {detail.enrollments
                    .filter((en) => ["registered", "waitlisted"].includes(en.status))
                    .map((en) => (
                      <div key={en.id} className="flex flex-wrap items-end gap-2">
                        <SubmitForm action={enrollmentAction} label={t("training.withdraw")} tone="secondary">
                          <input type="hidden" name="id" value={en.id} />
                          <input type="hidden" name="action" value="withdraw" />
                          <span className="text-sm">{en.employee}</span>
                        </SubmitForm>
                        {detail.course.pass_mark && (
                          <SubmitForm action={enrollmentAction} label={t("training.save")} tone="secondary">
                            <input type="hidden" name="id" value={en.id} />
                            <input type="hidden" name="action" value="score" />
                            <Field
                              name="score"
                              label={t("training.score")}
                              className="w-20"
                              defaultValue={en.score ?? ""}
                              inputMode="decimal"
                            />
                          </SubmitForm>
                        )}
                      </div>
                    ))}
                </div>
              </div>
            )}

            <h3 className="font-semibold">{t("training.costs")}</h3>
            <ul className="text-sm">
              {detail.costs.map((c) => (
                <li key={c.id}>
                  {t(`training.natures.${c.nature}`)} — {t("training.planned")} {c.planned} · {t("training.actual")}{" "}
                  {c.actual}
                  {c.funder ? ` · ${c.funder} ${c.funded}` : ""}
                </li>
              ))}
            </ul>
            {detail.manage && detail.status !== "cancelled" && (
              <SubmitForm action={addCost} label={t("training.add")}>
                <input type="hidden" name="id" value={detail.id} />
                <Select
                  name="nature"
                  label={t("training.nature")}
                  options={NATURES.map((n) => ({ value: n, label: t(`training.natures.${n}`) }))}
                />
                <Field name="planned" label={t("training.planned")} className="w-28" inputMode="decimal" />
                <Field name="actual" label={t("training.actual")} className="w-28" inputMode="decimal" />
                <Field name="funder" label={t("training.funder")} className="w-40" />
                <Field name="funded" label={t("training.funded")} className="w-28" inputMode="decimal" />
              </SubmitForm>
            )}
          </section>
        )}

        {list.manage && cat && (
          <section aria-labelledby="new" className="card p-4">
            <h2 id="new" className="mb-2 text-lg font-semibold">
              {t("training.newSession")}
            </h2>
            <SubmitForm action={createSession} label={t("training.create")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="course_id"
                label={t("training.course")}
                required
                placeholder=""
                options={cat.courses.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.name }))}
              />
              <Field name="starts_on" label={t("training.start")} type="date" required />
              <Field name="ends_on" label={t("training.end")} type="date" />
              <Field name="place" label={t("training.place")} className="w-48" />
              <Field name="capacity_min" label={t("training.min")} className="w-20" inputMode="numeric" />
              <Field
                name="capacity_max"
                label={t("training.max")}
                className="w-20"
                inputMode="numeric"
                defaultValue="12"
              />
              <Select
                name="trainer_ids"
                label={t("training.trainers")}
                multiple
                className="w-56"
                options={cat.trainers.map((x) => ({ value: x.id, label: x.label }))}
              />
            </SubmitForm>
          </section>
        )}

        <section aria-labelledby="list" className="card p-4">
          <h2 id="list" className="mb-2 text-lg font-semibold">
            {t("training.tabs.sessions")}
          </h2>
          {list.sessions.length === 0 ? (
            <p className="text-sm text-muted">{t("training.none")}</p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {list.sessions.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-3 py-2">
                  <Link className="font-mono text-brand underline" href={`/training/sessions?id=${x.id}`}>
                    {x.number}
                  </Link>
                  <span className="font-medium">{x.course_name}</span>
                  <span>
                    {formatDate(x.starts_on, intl)} – {formatDate(x.ends_on, intl)}
                  </span>
                  <span className="text-muted">{x.place}</span>
                  <span className="tabular-nums">
                    {x.registered}/{x.capacity_max}
                  </span>
                  <Badge tone={SESSION_TONE[x.status]}>{t(`training.sessionStatus.${x.status}`)}</Badge>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
