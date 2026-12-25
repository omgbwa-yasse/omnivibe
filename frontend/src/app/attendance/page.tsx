import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { LEAVE_TONE, me, minutes } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";

import { attachFile, punchMe, requestAction, requestLeave } from "./actions";
import { AttendanceTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.title") };
}

/** F24 — « Mon temps »: punch, month days, balances, requests. */
export default async function MyTimePage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data;
  try {
    data = await me(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const head = (
    <>
      <ControlPanel crumbs={[{ label: t("attendance.title") }]} />
      <AttendanceTabs current="/attendance" />
    </>
  );
  if (!data.employee)
    return (
      <>
        {head}
        <div className="p-4">
          <EmptyState title={t("attendance.noFile")} />
        </div>
      </>
    );
  const last = data.today?.at(-1);
  return (
    <>
      {head}
      <div className="grid gap-4 p-4 lg:grid-cols-3">
        <section aria-labelledby="punch" className="card p-4">
          <h2 id="punch" className="mb-2 text-lg font-semibold">
            {t("attendance.punch")}
          </h2>
          <ul className="mb-3 text-sm">
            {(data.today ?? []).map((p) => (
              <li key={p.id}>
                {t(`attendance.direction.${p.direction}`)} — {formatDateTime(p.at, intl)}
              </li>
            ))}
            {!data.today?.length && <li className="text-muted">{t("attendance.noPunch")}</li>}
          </ul>
          <SubmitForm
            action={punchMe}
            label={last?.direction === "in" ? t("attendance.punchOut") : t("attendance.punchIn")}
          >
            <input type="hidden" name="entity_id" value={entity.id} />
            <input type="hidden" name="direction" value={last?.direction === "in" ? "out" : "in"} />
          </SubmitForm>
        </section>

        <section aria-labelledby="bal" className="card p-4 lg:col-span-2">
          <h2 id="bal" className="mb-2 text-lg font-semibold">
            {t("attendance.balances")}
          </h2>
          <table className="w-full text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="p-1.5">{t("attendance.type")}</th>
                <th className="p-1.5">{t("attendance.earned")}</th>
                <th className="p-1.5">{t("attendance.taken")}</th>
                <th className="p-1.5">{t("attendance.pending")}</th>
                <th className="p-1.5">{t("attendance.available")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line tabular-nums">
              {(data.balances ?? []).map((b) => (
                <tr key={b.absence_type}>
                  <td className="p-1.5">{b.absence_type_name}</td>
                  <td className="p-1.5">{b.earned}</td>
                  <td className="p-1.5">{b.taken}</td>
                  <td className="p-1.5">{b.pending}</td>
                  <td className="p-1.5 font-semibold">{b.available}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section aria-labelledby="req" className="card p-4 lg:col-span-3">
          <h2 id="req" className="mb-2 text-lg font-semibold">
            {t("attendance.newRequest")}
          </h2>
          <SubmitForm action={requestLeave} label={t("attendance.send")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Select
              name="absence_type_id"
              label={t("attendance.type")}
              required
              options={(data.absence_types ?? []).map((a) => ({ value: a.id, label: a.name }))}
            />
            <Field name="starts_on" type="date" label={t("attendance.from")} required />
            <Field name="ends_on" type="date" label={t("attendance.to")} />
            <label className="flex items-center gap-1 text-sm">
              <input type="checkbox" name="start_afternoon" /> {t("attendance.startAfternoon")}
            </label>
            <label className="flex items-center gap-1 text-sm">
              <input type="checkbox" name="end_morning" /> {t("attendance.endMorning")}
            </label>
            <Field name="reason" label={t("attendance.reason")} className="w-64" />
          </SubmitForm>
          <ul className="mt-4 divide-y divide-line">
            {(data.requests ?? []).map((r) => (
              <li key={r.id} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                <span className="font-medium">{r.number || "—"}</span>
                <span>{r.absence_type_name}</span>
                <span className="text-muted">
                  {formatDate(r.starts_on, intl)} → {formatDate(r.ends_on, intl)} ({r.days} {t("attendance.days")})
                </span>
                <Badge tone={LEAVE_TONE[r.status]}>{t(`attendance.status.${r.status}`)}</Badge>
                {r.has_attachment ? (
                  <a
                    className="text-brand underline"
                    href={`/attendance/file?path=${encodeURIComponent(`attendance/requests/${r.id}/attachment`)}`}
                  >
                    {t("attendance.attachment")}
                  </a>
                ) : (
                  !["rejected", "cancelled"].includes(r.status) && (
                    <SubmitForm action={attachFile} label={t("attendance.attach")} tone="secondary">
                      <input type="hidden" name="id" value={r.id} />
                      <input
                        type="file"
                        name="file"
                        accept=".pdf,.jpg,.jpeg,.png"
                        className="text-xs"
                        aria-label={t("attendance.attachment")}
                      />
                    </SubmitForm>
                  )
                )}
                {r.allowed_actions.includes("cancel") && (
                  <SubmitForm action={requestAction} label={t("attendance.actions.cancel")} tone="secondary">
                    <input type="hidden" name="id" value={r.id} />
                    <input type="hidden" name="action" value="cancel" />
                  </SubmitForm>
                )}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="days" className="card p-4 lg:col-span-3">
          <h2 id="days" className="mb-2 text-lg font-semibold">
            {t("attendance.month")}
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("attendance.date")}</th>
                  <th className="p-1.5">{t("attendance.dayStatus")}</th>
                  <th className="p-1.5">{t("attendance.planned")}</th>
                  <th className="p-1.5">{t("attendance.worked")}</th>
                  <th className="p-1.5">{t("attendance.late")}</th>
                  <th className="p-1.5">{t("attendance.overtime")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line tabular-nums">
                {(data.days ?? []).map((d) => (
                  <tr key={d.date}>
                    <td className="p-1.5">{formatDate(d.date, intl)}</td>
                    <td className="p-1.5">{d.absence_type_code ?? d.status}</td>
                    <td className="p-1.5">{minutes(d.planned_minutes)}</td>
                    <td className="p-1.5">{minutes(d.worked_minutes)}</td>
                    <td className="p-1.5">{d.late_minutes ? minutes(d.late_minutes) : "—"}</td>
                    <td className="p-1.5">{d.overtime_minutes ? minutes(d.overtime_minutes) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </>
  );
}
