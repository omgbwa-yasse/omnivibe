import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { sheet } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";

import { AttendanceTabs } from "../tabs";
import { SheetForm } from "./sheet-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.sheet.title") };
}

const move = (day: string, n: number) => {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};

/** F25 — attendance sheet of a unit for one day, filled in by the line manager. */
export default async function SheetPage({ searchParams }: { searchParams: Promise<{ date?: string; unit?: string }> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data;
  try {
    data = await sheet(entity.id, sp.date, sp.unit);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const link = (day: string) => `/attendance/sheet?date=${day}&unit=${data.unit_id}`;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.sheet.title") }]}
      />
      <AttendanceTabs current="/attendance/sheet" />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-end gap-2">
          <Link className="btn-secondary" href={link(move(data.date, -1))} aria-label={t("attendance.sheet.previous")}>
            ←
          </Link>
          <form className="flex flex-wrap items-end gap-2" key={`${data.date}-${data.unit_id}`}>
            <label className="flex flex-col gap-1 text-sm">
              {t("attendance.sheet.date")}
              <input type="date" name="date" defaultValue={data.date} className="input h-9" />
            </label>
            <label className="flex flex-col gap-1 text-sm">
              {t("attendance.unit")}
              <select name="unit" defaultValue={data.unit_id} className="input h-9">
                {data.units.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.name}
                  </option>
                ))}
              </select>
            </label>
            <button className="btn-secondary">{t("attendance.sheet.show")}</button>
          </form>
          <Link className="btn-secondary" href={link(move(data.date, 1))} aria-label={t("attendance.sheet.next")}>
            →
          </Link>
        </div>
        {data.closed && <p className="text-sm text-warning-text">{t("attendance.sheet.closed")}</p>}
        {data.rows.length === 0 ? (
          <EmptyState title={t("attendance.sheet.empty")} />
        ) : (
          <SheetForm
            // Read again from the server after a save: the typed values are replaced by what is stored.
            key={`${data.date}-${data.unit_id}-${data.rows.map((r) => r.in + r.out).join()}`}
            entity={entity.id}
            sheet={data}
          />
        )}
      </div>
    </>
  );
}
