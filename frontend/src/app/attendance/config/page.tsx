import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { holidays, minutes, references, schedules } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

import {
  addHoliday,
  createAbsenceType,
  createSchedule,
  deleteHoliday,
  generateHolidays,
  importFile,
  installDefaults,
  toggleReference,
} from "../actions";
import { AttendanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.tabs.config") };
}

/** F02, F03, F21 — schedules, holidays, absence types and rules; idempotent defaults (T11). */
export default async function ConfigPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const year = new Date().getFullYear();
  let loaded;
  try {
    loaded = await Promise.all([
      schedules(entity.id),
      holidays(entity.id, year),
      references("absence-types", entity.id),
      references("accrual-rules", entity.id),
      references("overtime-rules", entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [sch, hol, types, accruals, ots] = loaded;
  const refs = [
    ["absence-types", t("attendance.absenceTypes"), types],
    ["accrual-rules", t("attendance.accrualRules"), accruals],
    ["overtime-rules", t("attendance.overtimeRules"), ots],
  ] as const;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.tabs.config") }]}
        actions={
          <SubmitForm action={installDefaults} label={t("attendance.installDefaults")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
          </SubmitForm>
        }
      />
      <AttendanceTabs current="/attendance/config" />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section aria-labelledby="sch" className="card p-4">
          <h2 id="sch" className="mb-2 text-lg font-semibold">
            {t("attendance.schedules")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {sch.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center gap-3 py-2">
                <span className="font-medium">{s.code}</span>
                <span>{s.name}</span>
                <span className="text-muted tabular-nums">
                  {minutes(s.weekly_minutes)} / {t("attendance.week")}
                </span>
                {s.is_default && <Badge tone="brand">{t("attendance.default")}</Badge>}
                {!s.is_active && <Badge>{t("attendance.archived")}</Badge>}
              </li>
            ))}
          </ul>
          <SubmitForm action={createSchedule} label={t("attendance.add")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
            <Field name="code" label={t("attendance.code")} required className="w-24" />
            <Field name="name" label={t("attendance.name")} required className="w-48" />
            <Select
              name="kind"
              label={t("attendance.scheduleKind")}
              options={(["fixed", "cyclic", "flexible"] as const).map((k) => ({
                value: k,
                label: t(`attendance.scheduleKinds.${k}`),
              }))}
            />
            <Field
              name="cycle_weeks"
              type="number"
              min={2}
              max={4}
              label={t("attendance.cycleWeeks")}
              className="w-24"
            />
            <Field name="cycle_start" type="date" label={t("attendance.cycleStart")} />
            <Field
              name="weekly_hours"
              type="number"
              min={1}
              max={60}
              step="0.5"
              label={t("attendance.weeklyHours")}
              className="w-28"
            />
            {[0, 1, 2, 3].map((w) => (
              <fieldset key={w} className="flex items-end gap-1 text-xs">
                <legend className="text-muted">{t("attendance.weekN", { n: w + 1 })}</legend>
                {[0, 1, 2, 3, 4, 5, 6].map((d) => (
                  <label key={d} className="flex flex-col items-center">
                    {t(`attendance.weekday.${d}`)}
                    <input type="checkbox" name={`weekday_${w}`} value={d} defaultChecked={w === 0 && d < 5} />
                  </label>
                ))}
              </fieldset>
            ))}
            <Field name="starts_at" type="time" label={t("attendance.startsAt")} defaultValue="08:00" />
            <Field name="ends_at" type="time" label={t("attendance.endsAt")} defaultValue="17:00" />
            <Field
              name="break_minutes"
              type="number"
              min={0}
              label={t("attendance.break")}
              defaultValue={60}
              className="w-24"
            />
            <label className="flex items-center gap-1 text-sm">
              <input type="checkbox" name="is_default" /> {t("attendance.default")}
            </label>
          </SubmitForm>
          <p className="mt-1 text-xs text-muted">{t("attendance.scheduleHelp")}</p>
        </section>

        <section aria-labelledby="hol" className="card p-4">
          <h2 id="hol" className="mb-2 text-lg font-semibold">
            {t("attendance.holidays")} {year}
          </h2>
          <SubmitForm action={generateHolidays} label={t("attendance.generate")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
            <input type="hidden" name="year" value={year} />
          </SubmitForm>
          <ul className="my-2 divide-y divide-line text-sm">
            {hol.map((h) => (
              <li key={h.id} className="flex items-center gap-3 py-1">
                <span className="w-28 tabular-nums">{formatDate(h.date, intl)}</span>
                <span className="flex-1">{h.name}</span>
                {!h.from_pack && (
                  <SubmitForm action={deleteHoliday} label={t("attendance.delete")} tone="secondary">
                    <input type="hidden" name="id" value={h.id} />
                  </SubmitForm>
                )}
              </li>
            ))}
          </ul>
          <SubmitForm action={addHoliday} label={t("attendance.add")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Field name="date" type="date" label={t("attendance.date")} required />
            <Field name="name" label={t("attendance.name")} required />
            <label className="flex items-center gap-1 text-sm">
              <input type="checkbox" name="paid" defaultChecked /> {t("attendance.paid")}
            </label>
          </SubmitForm>
        </section>

        <section aria-labelledby="imp" className="card p-4 lg:col-span-2">
          <h2 id="imp" className="mb-2 text-lg font-semibold">
            {t("attendance.importTitle")}
          </h2>
          <p className="mb-2 text-sm text-muted">{t("attendance.importHelp")}</p>
          <SubmitForm action={importFile} label={t("attendance.import")} tone="secondary">
            <input type="hidden" name="entity_id" value={entity.id} />
            <select name="kind" className="input h-9" aria-label={t("attendance.importKind")}>
              <option value="punches">{t("attendance.importKinds.punches")}</option>
              <option value="balances">{t("attendance.importKinds.balances")}</option>
            </select>
            <input type="file" name="file" accept=".csv,.txt" aria-label={t("attendance.importPunches")} />
            <label className="flex items-center gap-1 text-sm">
              <input type="checkbox" name="dry_run" defaultChecked /> {t("attendance.simulate")}
            </label>
          </SubmitForm>
        </section>

        {refs.map(([kind, title, rows]) => (
          <section key={kind} className="card p-4 lg:col-span-2">
            <h2 className="mb-2 text-lg font-semibold">{title}</h2>
            {kind === "absence-types" && (
              <SubmitForm action={createAbsenceType} label={t("attendance.add")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="code" label={t("attendance.code")} required className="w-24" />
                <Field name="name" label={t("attendance.name")} required className="w-48" />
                <select name="unit" className="input h-9" aria-label={t("attendance.unitOfType")}>
                  <option value="day">{t("attendance.typeUnit.day")}</option>
                  <option value="half_day">{t("attendance.typeUnit.half_day")}</option>
                  <option value="hour">{t("attendance.typeUnit.hour")}</option>
                </select>
                <input type="color" name="color" defaultValue="#2563eb" aria-label={t("attendance.color")} />
                {(["paid", "deducts_balance", "requires_attachment", "confidential"] as const).map((f) => (
                  <label key={f} className="flex items-center gap-1 text-sm">
                    <input type="checkbox" name={f} /> {t(`attendance.flags.${f}`)}
                  </label>
                ))}
              </SubmitForm>
            )}
            <ul className="divide-y divide-line text-sm">
              {rows.map((r) => (
                <li key={r.id} className="flex flex-wrap items-center gap-3 py-1.5">
                  <span className="w-20 font-medium">{String(r.code ?? "")}</span>
                  <span className="flex-1">{String(r.name ?? r.absence_type ?? "")}</span>
                  {r.is_active === false && <Badge>{t("attendance.archived")}</Badge>}
                  {r.is_active !== undefined && (
                    <SubmitForm
                      action={toggleReference}
                      label={r.is_active ? t("attendance.archive") : t("attendance.restore")}
                      tone="secondary"
                    >
                      <input type="hidden" name="kind" value={kind} />
                      <input type="hidden" name="id" value={r.id} />
                      <input type="hidden" name="active" value={r.is_active ? "false" : "true"} />
                    </SubmitForm>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
