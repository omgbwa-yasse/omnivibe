import type { Metadata } from "next";

import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { webhookDeliveries, webhookEvents, webhooksList, type DeliveryRow, type WebhookRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { NewWebhookForm, WebhookActions } from "./webhook-forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("webhooks.title") };
}

const TONE = { success: "success", pending: "warning", failed: "danger" } as const;

/** Module 7 — outgoing webhooks of the entity (api.manage_webhooks). */
export default async function WebhooksPage() {
  const { t, intl } = await getT();
  let entityId: number;
  let hooks: WebhookRow[];
  let events: { event: string; module: string }[];
  let logs: Record<number, DeliveryRow[]>;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [hooks, events] = await Promise.all([webhooksList(entity.id), webhookEvents()]);
    const lists = await Promise.all(hooks.map((h) => webhookDeliveries(h.id)));
    logs = Object.fromEntries(hooks.map((h, i) => [h.id, lists[i].slice(0, 10)]));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "short", timeStyle: "medium" });

  return (
    <>
      <ControlPanel crumbs={[{ label: t("config.title"), href: "/settings" }, { label: t("webhooks.title") }]} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_1.4fr]">
        <section className="card p-4" aria-labelledby="wh-new">
          <h2 id="wh-new" className="mb-1 text-lg font-semibold">
            {t("webhooks.new")}
          </h2>
          <p className="mb-3 text-sm text-muted">{t("webhooks.help")}</p>
          <NewWebhookForm entityId={entityId} events={events} />
        </section>
        <section className="flex flex-col gap-4" aria-label={t("webhooks.title")}>
          {hooks.length === 0 && (
            <div className="card">
              <EmptyState title={t("webhooks.none")} />
            </div>
          )}
          {hooks.map((h) => (
            <article key={h.id} className="card flex flex-col gap-3 p-4">
              <header className="flex flex-wrap items-center gap-2">
                <h3 className="font-semibold">{h.name}</h3>
                <Badge tone={h.is_active ? "success" : "neutral"}>
                  {h.is_active ? t("webhooks.active") : t("webhooks.inactive")}
                </Badge>
                <code className="w-full text-xs break-all text-muted">{h.url}</code>
                <span className="text-xs text-muted">
                  {h.events.length ? h.events.join(", ") : t("webhooks.allEvents")}
                </span>
              </header>
              <WebhookActions hook={h} />
              {logs[h.id].length > 0 && (
                <table className="w-full text-xs">
                  <caption className="mb-1 text-start text-sm font-medium">{t("webhooks.log")}</caption>
                  <tbody className="divide-y divide-line">
                    {logs[h.id].map((d) => (
                      <tr key={d.id}>
                        <td className="py-1">{when.format(new Date(d.created_at))}</td>
                        <td className="py-1 font-mono">{d.event}</td>
                        <td className="py-1">
                          <Badge tone={TONE[d.status]}>{t(`webhooks.status.${d.status}`)}</Badge>
                        </td>
                        <td className="py-1 text-muted">
                          {d.response_code ?? ""} {d.error && <span title={d.error}>{d.error.slice(0, 40)}</span>}
                          {d.status === "pending" &&
                            d.attempts > 0 &&
                            ` · ${t("webhooks.attempts", { n: d.attempts })}`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </article>
          ))}
        </section>
      </div>
    </>
  );
}
