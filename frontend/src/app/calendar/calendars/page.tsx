import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Unit,
  allRows,
  calendarContext,
  listCalendars,
  type CalendarContext,
  type CalendarRow,
  type UnitRow,
} from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { CalendarForm, CalendarToggle } from "./calendar-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.manage") };
}

/** F01 — calendars of the entity (A14 create, A15 edit, deactivate, reactivate). */
export default async function CalendarsPage() {
  const { t } = await getT();
  let entityId = 0;
  let calendars: CalendarRow[];
  let ctx: CalendarContext;
  let units: UnitRow[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [calendars, ctx, units] = await Promise.all([
      listCalendars(entity.id, true),
      calendarContext(entity.id),
      allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const canManage = ctx.rights.includes("calendar.manage_calendar");

  return (
    <>
      <ControlPanel crumbs={[{ label: t("calendar.title"), href: "/calendar" }, { label: t("calendar.manage") }]} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_340px]">
        <section className="card overflow-x-auto" aria-labelledby="list">
          <h1 id="list" className="px-4 pt-4 text-xl font-medium">
            {t("calendar.manage")}
          </h1>
          <table className="mt-3 w-full text-sm">
            <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
              <tr>
                {["name", "kind", "owner", "visibility", "state"].map((c) => (
                  <th key={c} scope="col" className="px-3 py-2 text-start font-medium">
                    {t(`calendar.col.${c}`)}
                  </th>
                ))}
                <th scope="col" className="px-3 py-2">
                  <span className="sr-only">{t("calendar.col.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {calendars.map((c) => (
                <tr key={c.id} className={`border-t border-line align-top ${c.is_active ? "" : "opacity-60"}`}>
                  <td className="px-3 py-2">
                    <span
                      className="me-2 inline-block size-3 rounded-sm align-middle"
                      style={{ background: c.color }}
                      aria-hidden
                    />
                    {c.name}
                  </td>
                  <td className="px-3 py-2">{t(`calendar.kind.${c.kind}`)}</td>
                  <td className="px-3 py-2">{c.owner_name || "—"}</td>
                  <td className="px-3 py-2">{t(`calendar.visibility.${c.visibility}`)}</td>
                  <td className="px-3 py-2">
                    <Badge tone={c.is_active ? "success" : "neutral"}>
                      {t(c.is_active ? "calendar.active" : "calendar.inactive")}
                    </Badge>
                  </td>
                  <td className="px-3 py-2">
                    {(c.kind === "personal" ? c.can_write : canManage) && (
                      <details>
                        <summary className="cursor-pointer text-brand">{t("calendar.edit")}</summary>
                        <div className="mt-2 w-72 space-y-3">
                          <CalendarForm entityId={entityId} units={units} calendar={c} />
                          {c.kind !== "personal" && <CalendarToggle calendar={c} />}
                        </div>
                      </details>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="card h-fit p-4" aria-labelledby="add">
          <h2 id="add" className="mb-3 font-medium">
            {t("calendar.addCalendar")}
          </h2>
          {canManage ? (
            <CalendarForm entityId={entityId} units={units} />
          ) : (
            <p className="text-sm text-muted">{t("calendar.manageReadOnly")}</p>
          )}
        </section>
      </div>
    </>
  );
}
