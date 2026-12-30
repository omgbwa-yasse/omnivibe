"use client";

import { useEffect, useState } from "react";

import { forumReplies, sendForumReply, type ForumThread } from "@/app/association/[slug]/forum-actions";

/** Replies of a forum topic and the form to add one. Give it `key={topic.id}`: one thread per topic. */
export function AssociationForumThread({ topic, locale }: { topic: { id: number; title: string }; locale: string }) {
  const en = locale === "en";
  const [thread, setThread] = useState<ForumThread | null>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const unreachable = en ? "The server cannot be reached. Try again." : "Le serveur est injoignable. Réessayez.";

  useEffect(() => {
    let live = true;
    forumReplies(topic.id)
      .then((r) => live && ("error" in r ? setError(r.error) : setThread(r)))
      .catch(() => live && setError(unreachable));
    return () => {
      live = false;
    };
  }, [topic.id, unreachable]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() || sending) return;
    setSending(true);
    setError(null);
    try {
      const reply = await sendForumReply(topic.id, text.trim());
      if ("error" in reply) setError(reply.error);
      else {
        setThread((t) => ({ open: true, data: [...(t?.data ?? []), reply] }));
        setText("");
      }
    } catch {
      setError(unreachable);
    } finally {
      setSending(false);
    }
  }

  const time = new Intl.DateTimeFormat(en ? "en-GB" : "fr-FR", { dateStyle: "medium", timeStyle: "short" });
  return (
    <div className="flex flex-1 flex-col justify-between gap-4">
      {!thread && !error ? (
        <p className="text-sm text-muted">{en ? "Loading replies…" : "Chargement des réponses…"}</p>
      ) : (
        <ul className="flex flex-col gap-4">
          {(thread?.data ?? []).map((reply) => (
            <li key={reply.id} className="flex items-start gap-3">
              <span
                aria-hidden
                className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted/20 text-xs font-bold uppercase"
              >
                {reply.author.slice(0, 2)}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="text-sm font-semibold">{reply.mine ? (en ? "You" : "Vous") : reply.author}</span>
                  <span className="text-xs text-muted">{time.format(new Date(reply.created_at))}</span>
                </div>
                <p className="mt-1 whitespace-pre-line break-words text-sm">{reply.body}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
      <div className="border-t border-line pt-3">
        {error && (
          <p role="alert" className="mb-2 text-sm text-danger">
            {error}
          </p>
        )}
        {thread && !thread.open ? (
          <p className="text-sm text-muted">{en ? "This discussion is closed." : "Cette discussion est close."}</p>
        ) : (
          <form onSubmit={send} className="flex items-center gap-2">
            <input
              type="text"
              maxLength={5000}
              value={text}
              onChange={(e) => setText(e.target.value)}
              aria-label={en ? "Your message" : "Votre message"}
              placeholder={en ? `Message #${topic.title}` : `Envoyer un message dans #${topic.title}`}
              className="min-w-0 flex-1 rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
            />
            <button type="submit" disabled={sending || !text.trim()} className="btn-primary text-xs">
              {sending ? (en ? "Sending…" : "Envoi…") : en ? "Send" : "Envoyer"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
