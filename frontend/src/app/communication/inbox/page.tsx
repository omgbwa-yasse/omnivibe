import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ReplyForm } from "./reply-form";
import { type MetaTemplate, TemplateForm } from "./template-form";

export const metadata: Metadata = { title: "Boîte de réception" };

type Row = {
  id: number;
  number: string;
  customer: string;
  address: string;
  subject: string;
  channel: string;
  kind: string;
  status: string;
  unread: number;
  late: boolean;
  assignee: string;
  last: string | null;
};
type Msg = { id: number; direction: "in" | "out" | "note"; body: string; delivery: string; at: string; author: string };
type Thread = {
  id: number;
  number: string;
  status: string;
  customer: string;
  address: string;
  contact_id: string | null;
  lead_id: number | null;
  opportunity_id: number | null;
  allowed: string[];
  messages: Msg[];
};
type Inbox = {
  box: string;
  conversations: Row[];
  thread: Thread | null;
  canned: { shortcut: string; name: string }[];
  counts: { mine: number; unread: number; unassigned: number; late: number };
  can_reply: boolean;
};

const BOXES = [
  ["mine", "Mes conversations"],
  ["unassigned", "Sans agent"],
  ["late", "En retard"],
  ["waiting", "En attente du client"],
  ["all", "Toutes les ouvertes"],
  ["resolved", "Résolues"],
] as const;
type MetaInfo = {
  connected: boolean;
  account?: string;
  kind?: string;
  window_open?: boolean;
  window_ends_at?: string | null;
  agent_open?: boolean;
  statuses?: Record<string, "sent" | "delivered" | "read" | "failed">;
  templates?: MetaTemplate[];
};
const DELIVERY: Record<string, string> = { sent: "✓ envoyé", delivered: "✓✓ remis", read: "✓✓ lu", failed: "échec" };
const STATUS: Record<string, string> = { open: "Ouverte", pending: "En attente", resolved: "Résolue", closed: "Close" };
const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }) : "";

/** F02 — unified inbox of module 73: every channel in one list, the thread on the right. */
export default async function InboxPage({ searchParams }: { searchParams: Promise<{ box?: string; c?: string }> }) {
  const { box = "mine", c } = await searchParams;
  let data: Inbox;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const qs = new URLSearchParams({ entity: String(entity.id), box, ...(c ? { c } : {}) });
    data = await request<Inbox>("GET", `/communication/inbox?${qs}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const count: Record<string, number> = {
    mine: data.counts.mine,
    unassigned: data.counts.unassigned,
    late: data.counts.late,
  };
  const t = data.thread;
  let meta: MetaInfo = { connected: false };
  if (t) {
    try {
      meta = await request<MetaInfo>("GET", `/communication_meta/conversations/${t.id}`);
    } catch {
      meta = { connected: false }; // add-on not installed: the inbox works without it
    }
  }
  const whatsappClosed = meta.connected && meta.kind === "whatsapp" && !meta.window_open;
  const metaClosed = meta.connected && meta.kind !== "whatsapp" && !meta.window_open && !meta.agent_open;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Communication", href: "/apps/communication" },
          { label: "Boîte de réception" },
        ]}
      />
      <div className="grid min-h-[70vh] gap-0 p-4 md:grid-cols-[14rem_22rem_1fr]">
        <nav aria-label="Boîtes" className="flex flex-col gap-1 pr-3">
          {BOXES.map(([key, label]) => (
            <Link
              key={key}
              href={`/communication/inbox?box=${key}`}
              aria-current={key === data.box ? "page" : undefined}
              className={`flex justify-between rounded px-2 py-1.5 text-sm ${key === data.box ? "bg-brand-subtle font-medium text-brand" : "hover:bg-line/40"}`}
            >
              <span>{label}</span>
              {count[key] ? <span className="tabular-nums">{count[key]}</span> : null}
            </Link>
          ))}
          <Link href="/apps/communication/channels" className="mt-4 px-2 text-xs text-muted hover:underline">
            Canaux et agents
          </Link>
          <Link href="/communication/meta" className="px-2 text-xs text-muted hover:underline">
            Comptes WhatsApp et Meta
          </Link>
        </nav>
        <ul className="flex flex-col divide-y divide-line overflow-y-auto rounded-l-lg border border-line bg-surface">
          {data.conversations.length === 0 && <li className="p-4 text-sm text-muted">Aucune conversation.</li>}
          {data.conversations.map((r) => (
            <li key={r.id}>
              <Link
                href={`/communication/inbox?box=${data.box}&c=${r.id}`}
                aria-current={t?.id === r.id ? "true" : undefined}
                className={`flex flex-col gap-0.5 p-3 text-sm ${t?.id === r.id ? "bg-brand-subtle" : "hover:bg-line/30"}`}
              >
                <span className="flex justify-between gap-2">
                  <span className={`truncate ${r.unread ? "font-semibold" : ""}`}>{r.customer}</span>
                  <span className="shrink-0 text-xs text-muted">{when(r.last)}</span>
                </span>
                <span className="truncate text-muted">{r.subject}</span>
                <span className="flex gap-2 text-xs text-muted">
                  <span>{r.channel}</span>
                  <span>{STATUS[r.status] ?? r.status}</span>
                  {r.late && <span className="font-medium text-warning">En retard</span>}
                  {r.unread > 0 && <span className="font-medium text-brand">{r.unread} non lu(s)</span>}
                </span>
              </Link>
            </li>
          ))}
        </ul>
        <section
          aria-label="Conversation"
          className="flex flex-col rounded-r-lg border border-l-0 border-line bg-surface"
        >
          {!t ? (
            <p className="m-auto p-6 text-sm text-muted">Choisissez une conversation.</p>
          ) : (
            <>
              <header className="flex flex-wrap items-center gap-2 border-b border-line p-3">
                <h1 className="font-semibold">{t.customer}</h1>
                {t.address !== t.customer && <span className="text-sm text-muted">{t.address}</span>}
                <span className="text-xs text-muted">
                  {t.number} · {STATUS[t.status] ?? t.status}
                </span>
                <span className="ml-auto flex gap-2 text-sm">
                  {t.contact_id && <Link href={`/contacts/${t.contact_id}`}>Fiche contact</Link>}
                  {t.lead_id && <Link href={`/apps/crm/leads/${t.lead_id}`}>Piste CRM</Link>}
                  {t.opportunity_id && <Link href={`/apps/crm/opportunities/${t.opportunity_id}`}>Opportunité</Link>}
                  <Link href={`/apps/communication/conversations/${t.id}`}>Détails</Link>
                </span>
              </header>
              <ol className="flex flex-1 flex-col gap-2 overflow-y-auto p-3">
                {t.messages.map((m) => (
                  <li
                    key={m.id}
                    className={`max-w-[80%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap ${m.direction === "in" ? "self-start bg-line/40" : m.direction === "out" ? "self-end bg-brand-subtle" : "self-center border border-dashed border-warning bg-warning-subtle"}`}
                  >
                    {m.direction === "note" && <span className="mb-1 block text-xs font-medium">Note interne</span>}
                    {m.body}
                    <span className="mt-1 block text-right text-xs text-muted">
                      {m.author && `${m.author} · `}
                      {when(m.at)}
                      {m.delivery === "manual" && " · à envoyer à la main"}
                      {meta.statuses?.[String(m.id)]
                        ? ` · ${DELIVERY[meta.statuses[String(m.id)]]}`
                        : m.delivery === "failed" && " · échec d'envoi"}
                    </span>
                  </li>
                ))}
              </ol>
              {meta.connected && (
                <p
                  role="status"
                  className={`border-t border-line px-3 py-2 text-xs ${whatsappClosed || metaClosed ? "bg-warning-subtle" : "text-muted"}`}
                >
                  Via {meta.account}.{" "}
                  {meta.window_open
                    ? `Réponse libre jusqu'au ${when(meta.window_ends_at ?? null)}.`
                    : whatsappClosed
                      ? "Plus de 24 h depuis le dernier message du client : WhatsApp n'accepte qu'un modèle approuvé."
                      : metaClosed
                        ? "Plus de 7 jours depuis le dernier message du client : Meta n'accepte plus de réponse."
                        : "Plus de 24 h : la réponse part avec l'étiquette « réponse d'un agent » (7 jours au plus)."}
                </p>
              )}
              {data.can_reply && t.status !== "closed" && whatsappClosed && (
                <TemplateForm id={t.id} templates={meta.templates ?? []} />
              )}
              {data.can_reply && t.status !== "closed" && !whatsappClosed && !metaClosed && (
                <ReplyForm id={t.id} canned={data.canned} allowed={t.allowed} />
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
