import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { ticket, type TicketDetail } from "@/lib/helpdesk";
import { formatDateTime } from "@/lib/labels";

import { TicketPanel } from "./panel";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const tk = await ticket(id).catch(() => null);
  return { title: tk ? `${tk.number} · ${tk.title}` : (await getT()).t("helpdesk.title") };
}

/** Ticket sheet: details, conversation (internal comments only for agents, RG06), actions. */
export default async function TicketPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let tk: TicketDetail;
  let members: Member[] = [];
  try {
    tk = await ticket(id);
    if (tk.allowed_actions.includes("assign")) members = await entityMembers(tk.entity_id).catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const items: [string, React.ReactNode][] = [
    [t("helpdesk.form.kind"), t(`helpdesk.kind.${tk.kind}`)],
    [t("helpdesk.form.priority"), t(`helpdesk.priority.${tk.priority}`)],
    [t("helpdesk.form.category"), tk.category_label ?? "—"],
    [t("helpdesk.requester"), tk.requester_name],
    [t("helpdesk.agent"), tk.assignee_name ?? t("helpdesk.unassigned")],
    [t("helpdesk.team"), tk.team_name ?? "—"],
    [t("helpdesk.form.asset"), tk.asset_label ?? "—"],
    [t("helpdesk.due"), formatDateTime(tk.resolution_due, intl)],
  ];
  return (
    <>
      <ControlPanel crumbs={[{ label: t("helpdesk.title"), href: "/helpdesk" }, { label: tk.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(tk.status)}
          steps={flowSteps("ticket", String(tk.status), (v) => t(`helpdesk.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_20rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <h1 className="text-lg font-semibold">
                <span className="font-mono">{tk.number}</span> · {tk.title}
              </h1>
              <div className="flex gap-2">
                {tk.breached && <Badge tone="danger">{t("helpdesk.stats.breached")}</Badge>}
              </div>
            </div>
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm md:grid-cols-4">
              {items.map(([k, v]) => (
                <div key={k}>
                  <dt className="text-muted">{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
            {tk.description && <p className="mt-3 text-sm whitespace-pre-line">{tk.description}</p>}
            {tk.resolution && (
              <div className="mt-3 rounded-md bg-success-subtle p-3 text-sm">
                <p className="font-medium">{t("helpdesk.resolution")}</p>
                <p className="whitespace-pre-line">{tk.resolution}</p>
              </div>
            )}
            {tk.cancel_reason && <p className="mt-3 text-sm text-muted">{tk.cancel_reason}</p>}
          </section>
          <section className="card p-4" aria-labelledby="conv">
            <h2 id="conv" className="mb-2 font-medium">
              {t("helpdesk.conversation")}
            </h2>
            {tk.comments.length === 0 ? (
              <p className="text-sm text-muted">{t("helpdesk.noComment")}</p>
            ) : (
              <ul className="flex flex-col gap-3">
                {tk.comments.map((c) => (
                  <li
                    key={c.id}
                    className={`rounded-md p-3 text-sm ${c.internal ? "bg-warning-subtle" : "bg-gray-100 dark:bg-gray-900"}`}
                  >
                    <p className="text-muted">
                      {c.author} · {formatDateTime(c.created_at, intl)}
                      {c.internal && ` · ${t("helpdesk.internal")}`}
                    </p>
                    <p className="whitespace-pre-line">{c.body}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
        <aside className="card h-fit p-4">
          <TicketPanel ticket={tk} members={members} />
        </aside>
      </div>
    </>
  );
}
