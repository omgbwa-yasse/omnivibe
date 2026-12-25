import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { calendarContext, listCalendars, type CalendarContext, type CalendarRow } from "@/lib/api";
import { isDate, todayIn } from "@/lib/calendar";
import { NoEntity, currentEntity } from "@/lib/entity";

import { EventForm } from "../event-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.new") };
}

/** F02 — new event, pre-filled from the clicked slot (F02.2). */
export default async function NewEventPage({
  searchParams,
}: {
  searchParams: Promise<{ date?: string; time?: string }>;
}) {
  const sp = await searchParams;
  const { t } = await getT();
  let ctx: CalendarContext;
  let calendars: CalendarRow[];
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [ctx, calendars] = await Promise.all([calendarContext(entity.id), listCalendars(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const date = isDate(sp.date) ? sp.date : todayIn(ctx.settings.timezone);
  const time = sp.time && /^\d{2}:\d{2}$/.test(sp.time) ? sp.time : undefined;
  return (
    <>
      <ControlPanel crumbs={[{ label: t("calendar.title"), href: "/calendar" }, { label: t("calendar.new") }]} />
      <div className="p-4">
        <h1 className="mb-4 text-xl font-medium">{t("calendar.new")}</h1>
        <EventForm entityId={entityId} ctx={ctx} calendars={calendars} date={date} time={time} />
      </div>
    </>
  );
}
