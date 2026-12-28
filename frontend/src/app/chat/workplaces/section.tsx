"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Hash, Lock, Send, Users } from "lucide-react";

import { wpConversations, wpPost, wpThread, type WpConversation, type WpThread } from "./actions";

const ICON = { channel: Hash, group: Users, private: Lock };

/** Add-on chat_workplaces — section « Espaces de travail » of the chat (polls every 5 s like the chat). */
export function WorkplacesSection({ entityId, initial }: { entityId: number; initial: WpConversation[] }) {
  const [list, setList] = useState(initial);
  const [open, setOpen] = useState<number | null>(initial[0]?.id ?? null);
  // Phones: the list or one conversation, never both side by side.
  const [phoneList, setPhoneList] = useState(true);
  const [thread, setThread] = useState<WpThread | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const end = useRef<HTMLDivElement>(null);

  const refresh = useCallback(async () => {
    setList(await wpConversations(entityId).catch(() => []));
    if (open) setThread(await wpThread(open).catch(() => null));
  }, [entityId, open]);

  useEffect(() => {
    const first = requestAnimationFrame(() => void refresh());
    const id = setInterval(() => void refresh(), 5000);
    return () => {
      cancelAnimationFrame(first);
      clearInterval(id);
    };
  }, [refresh]);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [thread?.messages.length]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!open || !draft.trim()) return;
    setSending(true);
    const r = await wpPost(open, draft.trim());
    setSending(false);
    if (r.ok) {
      setDraft("");
      setError("");
      await refresh();
    } else setError(r.error ?? "");
  }

  if (list.length === 0) {
    return (
      <p className="card m-4 p-6 text-center text-muted">
        Aucune conversation : vous n&apos;êtes membre d&apos;aucun espace de travail actif.
      </p>
    );
  }

  return (
    <div className="grid h-[calc(100dvh-140px)] min-h-0 grid-cols-1 max-md:h-[calc(100dvh-13rem)] md:grid-cols-[280px_1fr]">
      <aside
        className={`flex flex-col overflow-y-auto border-r p-2 ${phoneList ? "" : "max-md:hidden"}`}
        aria-label="Conversations des espaces"
      >
        {list.map((c) => {
          const Icon = ICON[c.kind];
          return (
            <button
              key={c.id}
              type="button"
              onClick={() => {
                setOpen(c.id);
                setPhoneList(false);
              }}
              aria-current={open === c.id}
              className={`flex flex-col rounded-md px-2 py-1.5 text-start text-sm hover:bg-canvas ${open === c.id ? "bg-canvas font-medium" : ""}`}
            >
              <span className="flex items-center gap-1.5">
                <Icon className="size-3.5 shrink-0 text-muted" aria-hidden />
                <span className="truncate">{c.name}</span>
                {c.unread > 0 && (
                  <span className="ms-auto rounded-full bg-brand px-1.5 text-xs text-white">{c.unread}</span>
                )}
              </span>
              <span className="truncate text-xs text-muted">{c.workplace.name}</span>
              {c.last && (
                <span className="truncate text-xs text-muted">
                  {c.last.author} : {c.last.body}
                </span>
              )}
            </button>
          );
        })}
      </aside>
      <section
        className={`flex min-h-0 flex-col ${phoneList ? "max-md:hidden" : ""}`}
        aria-label={thread?.conversation.name ?? "Conversation"}
      >
        <button
          type="button"
          onClick={() => setPhoneList(true)}
          className="flex min-h-11 items-center gap-1 border-b px-3 text-sm font-medium text-brand md:hidden"
        >
          ← Conversations
        </button>
        {thread && (
          <header className="border-b px-4 py-2">
            <h2 className="font-medium">{thread.conversation.name}</h2>
            <p className="text-xs text-muted">Espace : {thread.conversation.workplace}</p>
          </header>
        )}
        <ol className="flex flex-1 flex-col gap-2 overflow-y-auto p-4">
          {thread?.messages.map((m) => (
            // WhatsApp / Messenger bubbles: mine on the right in the brand colour, the others on the left.
            <li key={m.id} className={`flex ${m.mine ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[75%] rounded-2xl px-3 py-1.5 text-sm shadow-sm ${
                  m.mine ? "rounded-br-sm bg-brand text-white" : "rounded-bl-sm border border-line bg-surface"
                }`}
              >
                {!m.mine && <p className="text-xs font-semibold text-brand">{m.author}</p>}
                <p className="whitespace-pre-wrap break-words">{m.body}</p>
                <p className={`mt-0.5 text-end text-[11px] ${m.mine ? "text-white/75" : "text-muted"}`}>
                  {m.edited ? "modifié · " : ""}
                  {new Date(m.created_at).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" })}
                </p>
              </div>
            </li>
          ))}
          <div ref={end} />
        </ol>
        {thread?.conversation.can_post ? (
          <form onSubmit={send} className="flex gap-2 border-t p-3">
            <label htmlFor="wp-draft" className="sr-only">
              Répondre dans l&apos;espace
            </label>
            <textarea
              id="wp-draft"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  e.currentTarget.form?.requestSubmit();
                }
              }}
              rows={1}
              placeholder="Répondre… (@nom pour mentionner)"
              className="input min-h-9 flex-1 resize-none"
            />
            <button type="submit" className="btn-primary" disabled={sending || !draft.trim()} aria-label="Envoyer">
              <Send className="size-4" aria-hidden />
            </button>
            {error && (
              <p role="alert" className="text-sm text-danger-text">
                {error}
              </p>
            )}
          </form>
        ) : (
          thread && (
            <p className="border-t p-3 text-sm text-muted">Vous pouvez lire cette conversation, mais pas y écrire.</p>
          )
        )}
      </section>
    </div>
  );
}
