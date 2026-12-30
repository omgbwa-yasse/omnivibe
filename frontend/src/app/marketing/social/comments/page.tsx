import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { RefreshButton } from "../op-form";
import { NETWORK, SocialTabs } from "../tabs";
import { HideButton, LeadForm, ReplyForm, ThreadOps } from "./thread-forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "Comments" : "Commentaires" };
}

type Comment = { id: number; author: string; text: string; at: string; ours: boolean; hidden: boolean };
type Row = Comment & { network: string; state: string; replies: number; post: string; assignee: string };
type Thread = Comment & {
  network: string;
  account: string;
  state: "new" | "answered" | "closed";
  post: string;
  post_text: string;
  post_url: string;
  assignee_id: number | null;
  lead_id: number | null;
  reach: string;
  replies: Comment[];
};
type Inbox = {
  box: string;
  threads: Row[];
  thread: Thread | null;
  canned: { name: string; text: string }[];
  agents: { id: number; name: string }[];
  counts: { new: number; mine: number };
  can_operate: boolean;
  can_lead: boolean;
};

const BOXES = [
  ["new", "À traiter", "To handle"],
  ["mine", "Confiés à moi", "Assigned to me"],
  ["answered", "Répondus", "Answered"],
  ["closed", "Classés", "Closed"],
  ["all", "Tous", "All"],
] as const;

/** Comments under the posts: the threads on the left, the open one on the right. */
export default async function CommentsPage({ searchParams }: { searchParams: Promise<{ box?: string; c?: string }> }) {
  const { box = "new", c } = await searchParams;
  const { locale } = await getT();
  const en = locale === "en";
  let data: Inbox;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const qs = new URLSearchParams({ entity: String(entity.id), box, ...(c ? { c } : {}) });
    data = await request<Inbox>("GET", `/marketing_social_publish/inbox?${qs}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = (iso: string) =>
    new Date(iso).toLocaleString(en ? "en-GB" : "fr-FR", { dateStyle: "short", timeStyle: "short" });
  const t = data.thread;
  const visitor = en ? "Visitor" : "Visiteur";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Marketing", href: "/apps/marketing" },
          { label: en ? "Social networks" : "Réseaux sociaux", href: "/marketing/social" },
          { label: en ? "Comments" : "Commentaires" },
        ]}
        actions={data.can_operate && <RefreshButton label={en ? "Refresh" : "Actualiser"} />}
      />
      <SocialTabs current="comments" en={en} toHandle={data.counts.new} />
      <div className="flex flex-col gap-3 p-4">
        <nav aria-label={en ? "Boxes" : "Boîtes"} className="flex flex-wrap gap-1">
          {BOXES.map(([key, fr, english]) => (
            <Link
              key={key}
              href={`/marketing/social/comments?box=${key}`}
              aria-current={key === data.box ? "page" : undefined}
              className={`rounded px-3 py-2 text-sm ${key === data.box ? "bg-brand-subtle font-medium text-brand" : "hover:bg-line/40"}`}
            >
              {en ? english : fr}
              {key === "mine" && data.counts.mine > 0 && <span className="ml-1 tabular-nums">{data.counts.mine}</span>}
            </Link>
          ))}
        </nav>
        {data.threads.length === 0 && !t ? (
          <EmptyState title={en ? "No comment here" : "Aucun commentaire ici"} />
        ) : (
          <div className="grid items-start gap-4 md:grid-cols-[20rem_1fr]">
            <ul className={`card divide-y divide-line ${t ? "max-md:hidden" : ""}`}>
              {data.threads.length === 0 && (
                <li className="p-3 text-sm text-muted">{en ? "No comment here" : "Aucun commentaire ici"}</li>
              )}
              {data.threads.map((r) => (
                <li key={r.id}>
                  <Link
                    href={`/marketing/social/comments?box=${data.box}&c=${r.id}`}
                    aria-current={t?.id === r.id ? "true" : undefined}
                    className={`flex flex-col gap-0.5 p-3 text-sm ${t?.id === r.id ? "bg-brand-subtle" : "hover:bg-line/30"}`}
                  >
                    <span className="flex justify-between gap-2">
                      <span className={`truncate ${r.state === "new" ? "font-semibold" : ""}`}>
                        {r.author || visitor}
                      </span>
                      <span className="shrink-0 text-xs text-muted">{when(r.at)}</span>
                    </span>
                    <span className="truncate">{r.text}</span>
                    <span className="truncate text-xs text-muted">
                      {[NETWORK[r.network] ?? r.network, r.post, r.assignee].filter(Boolean).join(" · ")}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
            {!t ? (
              <p className="p-6 text-center text-sm text-muted max-md:hidden">
                {en ? "Choose a comment." : "Choisissez un commentaire."}
              </p>
            ) : (
              <section aria-labelledby="thread" className="card flex min-w-0 flex-col">
                <header className="flex flex-col gap-1 border-b border-line p-4">
                  <Link href={`/marketing/social/comments?box=${data.box}`} className="text-sm text-brand md:hidden">
                    {en ? "Back to the comments" : "Retour aux commentaires"}
                  </Link>
                  <h1 id="thread" className="font-semibold">
                    {t.post || (en ? "Post made outside Omni" : "Publication faite hors d’Omni")}
                  </h1>
                  {t.post_text && <p className="line-clamp-2 text-sm text-muted">{t.post_text}</p>}
                  <p className="text-sm text-muted">
                    {NETWORK[t.network] ?? t.network} · {t.account}
                    {t.lead_id && (
                      <>
                        {" · "}
                        <Link href={`/apps/crm/leads/${t.lead_id}`} className="text-brand hover:underline">
                          {en ? "CRM lead" : "Piste CRM"}
                        </Link>
                      </>
                    )}
                  </p>
                </header>
                <ol className="flex flex-col gap-3 p-4">
                  {[t, ...t.replies].map((m) => (
                    <li
                      key={m.id}
                      className={`max-w-[85%] rounded-lg px-3 py-2 text-sm ${m.ours ? "self-end bg-brand-subtle" : "self-start bg-line/40"}`}
                    >
                      <span className="block font-medium">{m.author || visitor}</span>
                      <span className={`break-words whitespace-pre-wrap ${m.hidden ? "text-muted line-through" : ""}`}>
                        {m.text}
                      </span>
                      <span className="mt-1 flex items-center gap-3 text-xs text-muted">
                        {when(m.at)}
                        {data.can_operate && !m.ours && t.network !== "linkedin" && (
                          <HideButton id={m.id} hidden={m.hidden} en={en} />
                        )}
                      </span>
                    </li>
                  ))}
                </ol>
                {data.can_operate && (
                  <div className="flex flex-col gap-4 border-t border-line p-4">
                    <ReplyForm key={t.id} id={t.id} canned={data.canned} en={en} />
                    <ThreadOps
                      key={`ops-${t.id}`}
                      id={t.id}
                      state={t.state}
                      agents={data.agents}
                      assignee={t.assignee_id}
                      en={en}
                    />
                    {data.can_lead && !t.lead_id && <LeadForm key={`lead-${t.id}`} id={t.id} reach={t.reach} en={en} />}
                  </div>
                )}
              </section>
            )}
          </div>
        )}
      </div>
    </>
  );
}
