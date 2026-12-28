import type { Metadata } from "next";
import Link from "next/link";
import { X } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { allRows, Unit, type UnitRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import {
  addDays,
  cycles,
  grid,
  mondayOf,
  posts,
  ROSTER_TONE,
  rosters,
  shiftTypes,
  teams,
  type Grid,
} from "@/lib/shifts";

import { addShift, cancelShift, copyWeek, createRoster, generate, importShifts, rosterAction } from "../actions";
import { ShiftsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("shifts.tabs.planning") };
}

type Search = { roster?: string; from?: string; check?: string };

/** F05–F10, F14, F15 — rosters of the unit, week grid, generation, copy, checks, publication, lock. */
export default async function PlanningPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let list,
    units,
    g: Grid | null = null,
    refs;
  try {
    [list, units, refs] = await Promise.all([
      rosters(entity.id),
      allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
      Promise.all([shiftTypes(entity.id), posts(entity.id), teams(entity.id), cycles(entity.id)]),
    ]);
    const current = list.find((r) => r.id === sp.roster) ?? list[0];
    if (current) g = await grid(current.id, sp.from, sp.check === "1");
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [types, postList, teamList, cycleList] = refs;
  const head = (
    <>
      <ControlPanel crumbs={[{ label: t("shifts.title"), href: "/shifts" }, { label: t("shifts.tabs.planning") }]}>
        {list.length > 0 && (
          <form className="flex items-end gap-2 text-sm">
            <select name="roster" defaultValue={g?.roster.id} className="input h-8" aria-label={t("shifts.roster")}>
              {list.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.unit_name} — {r.name || `${r.starts_on} → ${r.ends_on}`}
                </option>
              ))}
            </select>
            <button className="btn-secondary h-8">{t("shifts.open")}</button>
          </form>
        )}
      </ControlPanel>
      <ShiftsTabs current="/shifts/planning" />
    </>
  );
  const newRoster = (
    <section aria-labelledby="new" className="card p-4">
      <h2 id="new" className="mb-2 text-lg font-semibold">
        {t("shifts.newRoster")}
      </h2>
      <SubmitForm action={createRoster} label={t("shifts.create")}>
        <input type="hidden" name="entity_id" value={entity.id} />
        <Select
          name="unit_id"
          label={t("shifts.unit")}
          required
          options={units.map((u) => ({ value: String(u.id), label: u.name }))}
        />
        <Field name="starts_on" type="date" label={t("shifts.from")} required />
        <Field name="ends_on" type="date" label={t("shifts.to")} required />
        <Field name="name" label={t("shifts.name")} className="w-48" />
      </SubmitForm>
    </section>
  );
  if (!g)
    return (
      <>
        {head}
        <div className="space-y-4 p-4">
          <EmptyState title={t("shifts.noRoster")} />
          {newRoster}
        </div>
      </>
    );

  const r = g.roster;
  const days = Array.from({ length: 7 }, (_, i) => addDays(g.from, i)).filter((d) => d <= g.to);
  const monday = mondayOf(g.from);
  const link = (from: string, check = sp.check) =>
    `/shifts/planning?roster=${r.id}&from=${from}${check ? `&check=${check}` : ""}`;
  const editable = g.can_plan && r.status !== "locked";
  const cell = (emp: string, day: string) => g.shifts.filter((x) => x.employee_id === emp && x.date === day);
  const issuesOf = (shiftId: string) => g.issues.filter((i) => i.shift_id === shiftId);
  const blocking = g.issues.filter((i) => i.level === "blocking").length;
  const exportUrl = (as?: string) =>
    `/shifts/file?path=${encodeURIComponent(`shifts/rosters/${r.id}/export`)}${as ? `&as=${as}` : ""}`;
  const hidden = <input type="hidden" name="roster_id" value={r.id} />;

  return (
    <>
      {head}
      <div className="space-y-4 p-4">
        <section aria-labelledby="roster" className="card p-4">
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="roster" className="text-lg font-semibold">
              {r.unit_name} — {r.name || t("shifts.roster")}
            </h2>
            <Badge tone={ROSTER_TONE[r.status]}>{t(`shifts.rosterStatus.${r.status}`)}</Badge>
            <span className="text-sm text-muted">
              {formatDate(r.starts_on, intl)} → {formatDate(r.ends_on, intl)}
            </span>
            <div className="ml-auto flex flex-wrap items-center gap-2">
              <a className="btn-secondary h-8" href={exportUrl()}>
                CSV
              </a>
              <a className="btn-secondary h-8" href={exportUrl("ics")}>
                iCalendar
              </a>
              <Link className="btn-secondary h-8" href={link(g.from, sp.check === "1" ? undefined : "1")}>
                {sp.check === "1" ? t("shifts.hideChecks") : t("shifts.check")}
              </Link>
              {g.can_publish && r.status === "draft" && (
                <SubmitForm action={rosterAction} label={t("shifts.publish")}>
                  {hidden}
                  <input type="hidden" name="action" value="publish" />
                </SubmitForm>
              )}
              {g.can_lock && r.status === "published" && (
                <SubmitForm action={rosterAction} label={t("shifts.lock")} tone="secondary">
                  {hidden}
                  <input type="hidden" name="action" value="lock" />
                </SubmitForm>
              )}
              {g.can_lock && r.status === "locked" && (
                <SubmitForm action={rosterAction} label={t("shifts.reopen")} tone="secondary">
                  {hidden}
                  <input type="hidden" name="action" value="reopen" />
                  <Field name="reason" label={t("shifts.reason")} required className="w-48" />
                </SubmitForm>
              )}
            </div>
          </div>
          {r.status === "published" && <p className="mt-1 text-sm text-muted">{t("shifts.publishedHint")}</p>}
        </section>

        <section aria-labelledby="grid" className="card p-4">
          <div className="mb-2 flex flex-wrap items-center gap-3">
            <h2 id="grid" className="text-lg font-semibold">
              {t("shifts.week")} {formatDate(g.from, intl)}
            </h2>
            {g.from > r.starts_on && (
              <Link
                className="btn-secondary"
                href={link(addDays(monday, -7) < r.starts_on ? r.starts_on : addDays(monday, -7))}
              >
                ← {t("shifts.previous")}
              </Link>
            )}
            {g.to < r.ends_on && (
              <Link className="btn-secondary" href={link(addDays(monday, 7))}>
                {t("shifts.next")} →
              </Link>
            )}
            {sp.check === "1" && (
              <Badge tone={blocking ? "danger" : g.issues.length ? "warning" : "success"}>
                {t("shifts.issuesCount", { blocking, total: g.issues.length })}
              </Badge>
            )}
          </div>
          {g.employees.length === 0 ? (
            <p className="text-sm text-muted">{t("shifts.noEmployee")}</p>
          ) : (
            <div className="overflow-x-auto">
              <table data-keep className="w-full min-w-[800px] border-collapse text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="p-1.5">{t("shifts.employee")}</th>
                    {days.map((d) => (
                      <th key={d} className="p-1.5">
                        {new Intl.DateTimeFormat(intl, { weekday: "short", day: "2-digit", month: "2-digit" }).format(
                          new Date(`${d}T12:00:00`),
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {g.employees.map((e) => (
                    <tr key={e.id}>
                      <th scope="row" className="p-1.5 text-left font-medium">
                        {e.name}
                        <div className="text-xs font-normal text-muted">{e.number}</div>
                      </th>
                      {days.map((d) => (
                        <td key={d} className="p-1 align-top">
                          {cell(e.id, d).map((x) => {
                            const iss = issuesOf(x.id);
                            return (
                              <div
                                key={x.id}
                                className={`mb-1 rounded px-1.5 py-1 text-xs ${x.status === "cancelled" ? "line-through opacity-50" : ""}`}
                                style={{
                                  borderLeft: `4px solid ${x.color}`,
                                  background: "var(--color-surface-2, #f4f4f5)",
                                }}
                                title={iss.map((i) => `${i.code} ${i.message}`).join("\n") || x.note}
                              >
                                <div className="font-semibold">
                                  {x.shift_type_code || "•"} {x.kind === "on_call" ? "☎" : ""}
                                  {iss.length > 0 && (
                                    <span
                                      className={
                                        iss.some((i) => i.level === "blocking") ? "text-danger" : "text-warning"
                                      }
                                    >
                                      {" "}
                                      ⚠ {iss.map((i) => i.code).join(" ")}
                                    </span>
                                  )}
                                </div>
                                <div className="tabular-nums">
                                  {x.start}–{x.end}
                                </div>
                                {x.post_name && <div className="text-muted">{x.post_name}</div>}
                                {editable && x.status === "planned" && (
                                  <SubmitForm
                                    action={cancelShift}
                                    label={<X className="size-3.5" role="img" aria-label={t("shifts.remove")} />}
                                    confirm={t("common.confirmAction", {
                                      action: `${t("shifts.remove")} ${x.start}–${x.end}`,
                                    })}
                                    tone="secondary"
                                    className="mt-1 flex flex-col gap-1"
                                  >
                                    <input type="hidden" name="id" value={x.id} />
                                    {r.status !== "draft" && (
                                      <Field name="reason" id={`reason-${x.id}`} label={t("shifts.reason")} required />
                                    )}
                                  </SubmitForm>
                                )}
                              </div>
                            );
                          })}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {sp.check === "1" && g.issues.length > 0 && (
          <section aria-labelledby="issues" className="card p-4">
            <h2 id="issues" className="mb-2 text-lg font-semibold">
              {t("shifts.issues")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {g.issues.map((i, n) => (
                <li key={n} className="flex flex-wrap gap-3 py-1.5">
                  <Badge tone={i.level === "blocking" ? "danger" : "warning"}>{i.code}</Badge>
                  <span>{i.employee}</span>
                  <span className="text-muted">{formatDate(i.date, intl)}</span>
                  <span>{i.message}</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {editable && (
          <div className="grid gap-4 lg:grid-cols-2">
            <section aria-labelledby="add" className="card p-4">
              <h2 id="add" className="mb-2 text-lg font-semibold">
                {t("shifts.addShift")}
              </h2>
              <SubmitForm action={addShift} label={t("shifts.add")}>
                {hidden}
                <Select
                  picker
                  name="employee_id"
                  label={t("shifts.employee")}
                  required
                  options={g.employees.map((e) => ({ value: e.id, label: e.name }))}
                />
                <Field
                  name="date"
                  type="date"
                  label={t("shifts.date")}
                  required
                  defaultValue={g.from}
                  min={r.starts_on}
                  max={r.ends_on}
                />
                <Select
                  name="shift_type_id"
                  label={t("shifts.shiftType")}
                  placeholder={t("shifts.freeHours")}
                  options={types
                    .filter((x) => x.is_active)
                    .map((x) => ({
                      value: x.id,
                      label: `${x.code} ${x.starts_at.slice(0, 5)}–${x.ends_at.slice(0, 5)}`,
                    }))}
                />
                <Field name="starts_at" type="time" label={t("shifts.start")} />
                <Field name="ends_at" type="time" label={t("shifts.end")} />
                <Select
                  name="post_id"
                  label={t("shifts.post")}
                  placeholder="—"
                  options={postList.filter((p) => p.is_active).map((p) => ({ value: p.id, label: p.name }))}
                />
                <Field name="note" label={t("shifts.note")} className="w-48" />
              </SubmitForm>
            </section>

            <section aria-labelledby="gen" className="card space-y-4 p-4">
              <h2 id="gen" className="text-lg font-semibold">
                {t("shifts.tools")}
              </h2>
              <SubmitForm action={generate} label={t("shifts.generate")} tone="secondary">
                {hidden}
                <Select
                  name="team_id"
                  label={t("shifts.team")}
                  required
                  options={teamList
                    .filter((x) => x.is_active && x.unit_id === r.unit_id)
                    .map((x) => ({ value: x.id, label: x.name }))}
                />
                <Select
                  name="cycle_id"
                  label={t("shifts.cycle")}
                  required
                  options={cycleList.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
                />
                <Select
                  name="post_id"
                  label={t("shifts.post")}
                  placeholder="—"
                  options={postList
                    .filter((p) => p.is_active && p.unit_id === r.unit_id)
                    .map((p) => ({ value: p.id, label: p.name }))}
                />
              </SubmitForm>
              <SubmitForm action={copyWeek} label={t("shifts.copyWeek")} tone="secondary">
                {hidden}
                <Field name="source" type="date" label={t("shifts.sourceMonday")} required defaultValue={monday} />
                <Field
                  name="target"
                  type="date"
                  label={t("shifts.targetMonday")}
                  required
                  defaultValue={addDays(monday, 7)}
                />
              </SubmitForm>
              <SubmitForm action={importShifts} label={t("shifts.import")} tone="secondary">
                {hidden}
                <input
                  type="file"
                  name="file"
                  accept=".csv,text/csv"
                  className="text-xs"
                  aria-label={t("shifts.file")}
                />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="dry_run" defaultChecked /> {t("shifts.simulate")}
                </label>
              </SubmitForm>
              <p className="text-xs text-muted">{t("shifts.importHint")}</p>
            </section>
          </div>
        )}
        {g.can_plan && newRoster}
      </div>
    </>
  );
}
