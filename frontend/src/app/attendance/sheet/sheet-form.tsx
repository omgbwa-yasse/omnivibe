"use client";

import { useState } from "react";

import { SubmitForm } from "@/components/submit-form";
import { useT } from "@/i18n/client";
import type { Sheet, SheetRow } from "@/lib/attendance";

import { saveSheet } from "../actions";

type Times = Record<string, { in: string; out: string }>;

/** Expected times of a row, limited to what has already happened. */
const expected = (r: SheetRow, now: { in: string; out: string }) => ({
  in: now.in || (r.started ? r.planned_in : ""),
  out: now.out || (r.ended ? r.planned_out : ""),
});

export function SheetForm({ entity, sheet }: { entity: number; sheet: Sheet }) {
  const { t } = useT();
  const [times, setTimes] = useState<Times>(() =>
    Object.fromEntries(sheet.rows.map((r) => [r.employee_id, { in: r.in, out: r.out }])),
  );
  const editable = sheet.rows.filter((r) => !r.locked);
  const markable = editable.filter((r) => r.started && !r.on_leave && !r.holiday);
  const mark = (rows: SheetRow[]) =>
    setTimes((old) => ({
      ...old,
      ...Object.fromEntries(rows.map((r) => [r.employee_id, expected(r, old[r.employee_id])])),
    }));

  const input = (r: SheetRow, side: "in" | "out", label: string) => (
    <input
      type="time"
      name={`${side}_${r.employee_id}`}
      aria-label={`${label} : ${r.name}`}
      value={times[r.employee_id][side]}
      onChange={(e) => {
        const value = e.target.value;
        setTimes((old) => ({ ...old, [r.employee_id]: { ...old[r.employee_id], [side]: value } }));
      }}
      className="input h-9 w-28"
    />
  );

  return (
    <SubmitForm
      action={saveSheet}
      label={t("attendance.sheet.save")}
      inline
      confirm={false}
      className="flex flex-col items-start gap-3"
    >
      <input type="hidden" name="entity_id" value={entity} />
      <input type="hidden" name="date" value={sheet.date} />
      <div className="flex w-full flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted">{t("attendance.sheet.help")}</p>
        {markable.length > 0 && (
          <button type="button" className="btn-secondary" onClick={() => mark(markable)}>
            {t("attendance.sheet.allPresent")}
          </button>
        )}
      </div>
      <div className="card w-full overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-line text-left text-muted">
              <th className="p-2 font-medium">{t("attendance.employee")}</th>
              <th className="p-2 font-medium">{t("attendance.sheet.expected")}</th>
              <th className="p-2 font-medium">{t("attendance.sheet.arrival")}</th>
              <th className="p-2 font-medium">{t("attendance.sheet.departure")}</th>
              <th className="p-2" />
            </tr>
          </thead>
          <tbody>
            {sheet.rows.map((r) => (
              <tr key={r.employee_id} className="border-b border-line last:border-0">
                <th scope="row" className="p-2 text-left font-medium">
                  {r.name}
                  {!r.locked && <input type="hidden" name="employee" value={r.employee_id} />}
                </th>
                <td className="p-2">
                  {r.planned_in ? (
                    <span className="tabular-nums">
                      {r.planned_in} – {r.planned_out}
                    </span>
                  ) : (
                    <span className="text-muted">{t("attendance.sheet.rest")}</span>
                  )}
                  {(r.shift || r.holiday || r.on_leave) && (
                    <span className="block text-xs text-muted">
                      {[r.shift, r.holiday, r.on_leave ? t("attendance.sheet.leave") : ""].filter(Boolean).join(" · ")}
                    </span>
                  )}
                </td>
                {r.locked ? (
                  <td className="p-2 text-muted" colSpan={3}>
                    <span className="tabular-nums">{r.punches.map((p) => p.at).join(" · ")}</span>
                    {r.locked !== "closed" && (
                      <span className="block text-xs">{t(`attendance.sheet.${r.locked}`)}</span>
                    )}
                  </td>
                ) : (
                  <>
                    <td className="p-2">{input(r, "in", t("attendance.sheet.arrival"))}</td>
                    <td className="p-2">{input(r, "out", t("attendance.sheet.departure"))}</td>
                    <td className="p-2 text-end">
                      {r.started && (
                        <button
                          type="button"
                          className="btn-secondary"
                          aria-label={t("attendance.sheet.presentFor", { name: r.name })}
                          onClick={() => mark([r])}
                        >
                          {t("attendance.sheet.present")}
                        </button>
                      )}
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <label className="flex w-full max-w-xl flex-col gap-1 text-sm">
        {t("attendance.sheet.reason")}
        <input name="note" maxLength={255} className="input" />
      </label>
    </SubmitForm>
  );
}
