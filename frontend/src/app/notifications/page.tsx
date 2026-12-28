import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { notificationsList, type NotificationRow } from "@/lib/api";

import { openNotification, readAll } from "./actions";
import { ConfirmButton } from "@/components/confirm-button";
import { modulesFor } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { ActivitySection, type ActivityFeed } from "./activity";
import { request } from "@/lib/api";
import { smsOutbox, type SmsOutbox } from "./sms/actions";
import { SmsSection } from "./sms/section";
import { PushToggle } from "./push-toggle";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("notifications.title") };
}

/** A06 — my notifications, most recent first; unread ones are marked. */
export default async function NotificationsPage({
  searchParams,
}: {
  searchParams: Promise<{ unread?: string; sms?: string; view?: string; app?: string }>;
}) {
  const sp = await searchParams;
  const unread = sp.unread === "true";
  const { t, intl, locale } = await getT();
  const activity = sp.view === "activity";
  let rows: NotificationRow[];
  try {
    rows = await notificationsList(unread);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  // Add-on notifications_sms_whatsapp: preferences and outbox below the list when it is installed.
  const entity = await currentEntity().catch(() => null);
  let sms: SmsOutbox | null = null;
  if (
    entity &&
    (await modulesFor(entity.id).catch(() => [])).some(
      (m) => m.name === "notifications_sms_whatsapp" && m.enabled !== false,
    )
  ) {
    sms = await smsOutbox(entity.id, sp.sms === "all").catch(() => null);
  }
  // Add-on notifications_push: the button that subscribes this device, when the add-on is on.
  let pushKey = "";
  if (
    entity &&
    (await modulesFor(entity.id).catch(() => [])).some((m) => m.name === "notifications_push" && m.enabled !== false)
  ) {
    pushKey = (await request<{ public_key: string }>("GET", "/notifications_push/key").catch(() => null))?.public_key ?? "";
  }
  let feed: ActivityFeed | null = null;
  const names: Record<string, string> = {};
  if (activity) {
    const q = sp.app ? `?app=${encodeURIComponent(sp.app)}` : "";
    feed = await request<ActivityFeed>("GET", `/notifications/activity${q}`).catch(() => null);
    if (entity) for (const m of await modulesFor(entity.id).catch(() => [])) names[m.name] = m.label;
  }
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });
  const text = (n: NotificationRow) => t(`notifications.kinds.${n.kind}`, { ...n.params, defaultValue: n.title });

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("notifications.title") }]}
        actions={
          <>
            {pushKey && <PushToggle publicKey={pushKey} locale={locale} />}
            <form action={readAll}>
              <ConfirmButton className="btn-secondary">{t("notifications.readAll")}</ConfirmButton>
            </form>
          </>
        }
      >
        <nav className="flex gap-2 text-sm" aria-label={t("notifications.filter")}>
          <Link
            href="/notifications"
            aria-current={!unread && !activity ? "page" : undefined}
            className="text-brand hover:underline"
          >
            {t("notifications.all")}
          </Link>
          <Link
            href="/notifications?unread=true"
            aria-current={unread ? "page" : undefined}
            className="text-brand hover:underline"
          >
            {t("notifications.unread")}
          </Link>
          <Link
            href="/notifications?view=activity"
            aria-current={activity ? "page" : undefined}
            className="text-brand hover:underline"
          >
            {locale === "en" ? "Activity by application" : "Activité par application"}
          </Link>
        </nav>
      </ControlPanel>
      <div className="mx-auto max-w-[900px] p-4">
        {activity ? (
          feed ? (
            <ActivitySection feed={feed} current={sp.app} names={names} lang={locale} intl={intl} />
          ) : (
            <EmptyState title={locale === "en" ? "Activity unavailable." : "Activité indisponible."} />
          )
        ) : rows.length === 0 ? (
          <EmptyState title={t("notifications.empty")} />
        ) : (
          <ul className="divide-y divide-line rounded border border-line bg-surface">
            {rows.map((n) => (
              <li key={n.id}>
                <form action={openNotification}>
                  <input type="hidden" name="id" value={n.id} />
                  <input type="hidden" name="link" value={n.link} />
                  <ConfirmButton
                    className={`flex w-full items-start gap-3 px-4 py-3 text-start hover:bg-gray-50 dark:hover:bg-gray-800 ${n.read_at ? "text-muted" : "font-medium"}`}
                  >
                    <span
                      aria-hidden
                      className={`mt-1.5 size-2 shrink-0 rounded-full ${n.read_at ? "bg-transparent" : "bg-brand"}`}
                    />
                    <span className="flex-1">
                      {text(n)}
                      {!n.read_at && <span className="sr-only"> ({t("notifications.unreadOne")})</span>}
                    </span>
                    <time dateTime={n.created_at} className="text-sm text-muted">
                      {when.format(new Date(n.created_at))}
                    </time>
                  </ConfirmButton>
                </form>
              </li>
            ))}
          </ul>
        )}
        {sms && entity && <SmsSection entityId={entity.id} data={sms} all={sp.sms === "all"} />}
      </div>
    </>
  );
}
