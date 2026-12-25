import type { Metadata } from "next";
import Link from "next/link";
import { TriangleAlert } from "lucide-react";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { TICKET_TONE, assets, helpdeskRefs, tickets, type TicketRow } from "@/lib/helpdesk";
import { formatDateTime } from "@/lib/labels";

import { TicketForm } from "./ticket-form";
import { HelpdeskTabs } from "./tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("helpdesk.title") };
}

type Search = { scope?: "mine" | "assigned" | "unassigned"; state?: "closed"; q?: string };

/** Tickets (F01–F09) with the R01 backlog for support managers, and the form to open a ticket. */
export default async function HelpdeskPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: TicketRow[] = [];
  let entityId = 0;
  let categories: { value: number; label: string }[] = [];
  let myAssets: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [list, refs, mine] = await Promise.all([
      tickets({ entity: entity.id, scope: sp.scope, state: sp.state ?? "open", q: sp.q, limit: 100 }),
      helpdeskRefs(entity.id),
      assets({ entity: entity.id, mine: "true" }),
    ]);
    rows = list.data;
    categories = refs.categories.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.label }));
    myAssets = mine.data.map((a) => ({ value: a.id, label: `${a.tag} ${a.name}` }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/helpdesk?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;

  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("helpdesk.title") }]}>
        <AddonLink addon="helpdesk_knowledge_base" href="/helpdesk/knowledge" label="Base de connaissances" />
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("helpdesk.search")}
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("helpdesk.search")}
            className="input"
          />
        </form>
      </ControlPanel>
      <HelpdeskTabs current="tickets" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("helpdesk.new")}>
          <TicketForm entityId={entityId} categories={categories} assets={myAssets} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("helpdesk.scope.label")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "mine", "assigned", "unassigned"] as const).map((s) => (
                <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                  {t(`helpdesk.scope.${s ?? "all"}`)}
                </Link>
              ))}
            </nav>
            <nav aria-label={t("helpdesk.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
              <Link href={href({ state: undefined })} className={chip(!sp.state)}>
                {t("helpdesk.open")}
              </Link>
              <Link href={href({ state: "closed" })} className={chip(sp.state === "closed")}>
                {t("helpdesk.closed")}
              </Link>
            </nav>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("helpdesk.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((tk) => (
                <li key={tk.id} className="flex items-start gap-3 px-4 py-3 hover:bg-gray-100 dark:hover:bg-gray-800">
                  <div className="min-w-0 flex-1">
                    <Link href={`/helpdesk/tickets/${tk.id}`} className="font-medium text-brand hover:underline">
                      <span className="font-mono">{tk.number}</span> · {tk.title}
                    </Link>
                    <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                      <span>{tk.requester_name}</span>
                      {tk.category_label && <span>{tk.category_label}</span>}
                      <span>{tk.assignee_name ?? t("helpdesk.unassigned")}</span>
                      {tk.resolution_due && (
                        <span
                          className={tk.breached ? "inline-flex items-center gap-1 font-medium text-danger-text" : ""}
                        >
                          {tk.breached && <TriangleAlert className="size-3.5" aria-hidden />}
                          {formatDateTime(tk.resolution_due, intl)}
                          {tk.breached && <span className="sr-only"> ({t("helpdesk.stats.breached")})</span>}
                        </span>
                      )}
                    </p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    {(tk.priority === "critical" || tk.priority === "high") && (
                      <Badge tone="danger">{t(`helpdesk.priority.${tk.priority}`)}</Badge>
                    )}
                    <Badge tone={TICKET_TONE[tk.status]}>{t(`helpdesk.status.${tk.status}`)}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
