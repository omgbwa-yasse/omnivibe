import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  calendarContext,
  getEvent,
  listCalendars,
  type CalendarContext,
  type CalendarRow,
  type EventDetail,
} from "@/lib/api";
import { wallDate } from "@/lib/calendar";
import { ApiNotFoundError } from "@/lib/outlet";

import { EventForm } from "../../event-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("calendar.edit") };
}

/** F05 — edit (only when the API lists "update"). */
export default async function EditEventPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let event: EventDetail;
  let ctx: CalendarContext;
  let calendars: CalendarRow[];
  try {
    event = await getEvent(id);
    [ctx, calendars] = await Promise.all([calendarContext(event.entity_id), listCalendars(event.entity_id)]);
  } catch (error) {
    if (error instanceof ApiNotFoundError) notFound();
    return <ApiErrorState error={error} />;
  }
  if (!event.allowed_actions.includes("update")) redirect(`/calendar/${id}`);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("calendar.title"), href: "/calendar" },
          { label: event.title, href: `/calendar/${id}` },
          { label: t("calendar.edit") },
        ]}
      />
      <div className="p-4">
        <h1 className="mb-4 text-xl font-medium">{t("calendar.edit")}</h1>
        <EventForm
          entityId={event.entity_id}
          ctx={ctx}
          calendars={calendars}
          event={event}
          date={wallDate(event.start)}
        />
      </div>
    </>
  );
}
