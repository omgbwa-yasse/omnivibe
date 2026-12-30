import Link from "next/link";
import { notFound } from "next/navigation";
import { Plus } from "lucide-react";

import { FormDialog } from "@/components/form-dialog";
import { ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import type { AssociationScope } from "@/lib/association-scope";

import { ReplyForm, TopicForm } from "./party-forum-forms";

type Topic = { id: number; title: string; description: string; status: string; representation: string | null };
type Message = { id: number; body: string; author: string | null; created_at: string };

/** Forum of one political party: its topics, then the messages of the open one (?topic=<id>). */
export async function PartyForum({ scope, topicId }: { scope: AssociationScope; topicId?: string }) {
  const { locale } = await getT();
  const en = locale === "en";
  const topics = await request<Topic[]>(
    "GET",
    `/associations_party_forum/topics?entity=${scope.entityId}&party=${scope.associationId}`,
  );
  const topic = topicId ? topics.find((t) => String(t.id) === topicId) : undefined;
  if (topicId && !topic) notFound();
  const messages = topic
    ? await request<Message[]>("GET", `/associations_party_forum/topics/${topic.id}/messages`)
    : [];
  const title = en ? scope.addon.en : scope.addon.fr;
  const create = (
    <FormDialog
      label={
        <span className="inline-flex items-center gap-1.5">
          <Plus className="size-4" aria-hidden /> {en ? "New topic" : "Nouveau sujet"}
        </span>
      }
    >
      <TopicForm entity={scope.entityId} party={scope.associationId} base={scope.base} en={en} />
    </FormDialog>
  );
  return (
    <>
      <ControlPanel
        crumbs={[...scope.crumbs, { label: title, href: scope.base }, ...(topic ? [{ label: topic.title }] : [])]}
      />
      <main className="flex flex-col gap-4 p-4">
        {topic ? (
          <>
            <ul className="card divide-y divide-line">
              {messages.map((m) => (
                <li key={m.id} className="px-4 py-3">
                  <p className="text-xs text-muted">
                    {m.author ?? "—"} ·{" "}
                    {new Date(m.created_at).toLocaleString(en ? "en-GB" : "fr-FR", {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </p>
                  <p className="mt-1 whitespace-pre-line break-words">{m.body}</p>
                </li>
              ))}
              {!messages.length && (
                <li className="px-4 py-3 text-sm text-muted">{en ? "No message yet." : "Aucun message."}</li>
              )}
            </ul>
            {topic.status === "open" ? (
              <ReplyForm key={messages.length} topic={topic.id} base={scope.base} en={en} />
            ) : (
              <p className="text-sm text-muted">{en ? "This topic is closed." : "Ce sujet est fermé."}</p>
            )}
          </>
        ) : topics.length ? (
          <>
            <div>{create}</div>
            <ul className="card divide-y divide-line">
              {topics.map((t) => (
                <li key={t.id}>
                  <Link href={`${scope.base}?topic=${t.id}`} className="block px-4 py-3 hover:bg-brand-subtle/40">
                    <span className="font-medium text-brand">{t.title}</span>
                    {t.representation && <span className="ms-2 text-sm text-muted">{t.representation}</span>}
                    {t.description && <span className="mt-0.5 block truncate text-sm text-muted">{t.description}</span>}
                  </Link>
                </li>
              ))}
            </ul>
          </>
        ) : (
          <EmptyState title={en ? "No topic yet" : "Aucun sujet pour le moment"} action={create} />
        )}
      </main>
    </>
  );
}
