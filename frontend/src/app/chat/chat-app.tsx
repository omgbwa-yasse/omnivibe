"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Hash, Lock, Megaphone, MessageSquare, Plus, Search, Send, Sparkles, Users, X } from "lucide-react";

import { RichText } from "@/components/rich-text";

type Channel = {
  id: number;
  kind: "public" | "private" | "announce" | "unit" | "direct" | "group";
  name: string;
  topic?: string;
  unread?: number;
  mentions?: number;
  muted?: boolean;
  members?: number;
};
type Msg = {
  id: number;
  channel_id: number;
  parent_id: number | null;
  author_id: number | null;
  author: string;
  body: string;
  state: "" | "edited" | "deleted" | "hidden";
  created_at: string;
  reply_count: number;
  is_pinned: boolean;
  mentions_me: boolean;
  reactions: Record<string, number>;
  files: { id: number; name: string; size: number }[];
};
type Feed = {
  me: number;
  channels: Channel[];
  messages: Msg[];
  channel?: {
    id: number;
    kind: string;
    name: string;
    topic: string;
    status: string;
    can_post: boolean;
    is_member: boolean;
  };
};
type Person = { id: number; username: string; name: string };

const TEXT = {
  fr: {
    channels: "Canaux",
    discussions: "Discussions",
    browse: "Parcourir les canaux",
    newChat: "Nouvelle discussion",
    join: "Rejoindre",
    write: "Écrire un message… (Entrée pour envoyer, Maj+Entrée pour aller à la ligne)",
    reply: "Répondre dans le fil",
    replies: "réponses",
    thread: "Fil de discussion",
    deleted: "Message supprimé",
    hidden: "Message masqué par la modération",
    edited: "modifié",
    delete: "Supprimer",
    empty: "Aucun message pour l'instant. Lancez la conversation !",
    choose: "Choisissez un canal ou une discussion.",
    readOnly: "Vous ne pouvez pas écrire ici.",
    search: "Rechercher un collègue…",
    start: "Démarrer",
    older: "Messages plus anciens",
    status: { available: "Disponible", away: "Absent", busy: "Ne pas déranger", offline: "Hors ligne" },
    close: "Fermer",
    noChannel: "Aucun autre canal à rejoindre.",
  },
  en: {
    channels: "Channels",
    discussions: "Discussions",
    browse: "Browse channels",
    newChat: "New discussion",
    join: "Join",
    write: "Write a message… (Enter to send, Shift+Enter for a new line)",
    reply: "Reply in thread",
    replies: "replies",
    thread: "Thread",
    deleted: "Message deleted",
    hidden: "Message hidden by moderation",
    edited: "edited",
    delete: "Delete",
    empty: "No messages yet. Start the conversation!",
    choose: "Choose a channel or a discussion.",
    readOnly: "You cannot write here.",
    search: "Search a colleague…",
    start: "Start",
    older: "Older messages",
    status: { available: "Available", away: "Away", busy: "Do not disturb", offline: "Offline" },
    close: "Close",
    noChannel: "No other channel to join.",
  },
};
const QUICK = ["👍", "✅", "😄", "🙏"];

async function call<T>(path: string, init?: { body?: unknown; query?: Record<string, string | number | null> }) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(init?.query ?? {})) if (v !== null && v !== undefined) q.set(k, String(v));
  const res = await fetch(`/chat/api/${path}${q.size ? `?${q}` : ""}`, {
    method: init?.body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: init?.body === undefined ? undefined : JSON.stringify(init.body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.message ?? `HTTP ${res.status}`);
  return data as T;
}

function icon(kind: Channel["kind"]) {
  if (kind === "private") return <Lock className="size-4" aria-hidden />;
  if (kind === "announce") return <Megaphone className="size-4" aria-hidden />;
  if (kind === "unit") return <Users className="size-4" aria-hidden />;
  if (kind === "direct" || kind === "group") return <MessageSquare className="size-4" aria-hidden />;
  return <Hash className="size-4" aria-hidden />;
}

function time(iso: string, lang: "fr" | "en") {
  const d = new Date(iso);
  const today = new Date().toDateString() === d.toDateString();
  return d.toLocaleString(
    lang === "en" ? "en-GB" : "fr-FR",
    today
      ? { hour: "2-digit", minute: "2-digit" }
      : { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" },
  );
}

function MessageView({
  m,
  me,
  lang,
  onReact,
  onThread,
  onDelete,
}: {
  m: Msg;
  me: number;
  lang: "fr" | "en";
  onReact: (m: Msg, e: string) => void;
  onThread?: (m: Msg) => void;
  onDelete: (m: Msg) => void;
}) {
  const t = TEXT[lang];
  const removed = m.state === "deleted" || m.state === "hidden";
  const mine = m.author_id === me;
  // WhatsApp-like bubbles: own messages on the right in the brand colour, others on the left with their name.
  return (
    <li className={`group flex px-3 py-1 ${mine ? "justify-end" : "justify-start"}`}>
      <div className={`flex max-w-[75%] flex-col ${mine ? "items-end" : "items-start"}`}>
        <div
          className={`relative rounded-2xl px-3 py-1.5 shadow-sm ${
            mine ? "rounded-br-sm bg-brand text-white" : "rounded-bl-sm border border-line bg-surface text-fg"
          } ${m.mentions_me && !mine ? "ring-2 ring-amber-400" : ""}`}
        >
          {!mine && <p className="text-xs font-semibold text-brand">{m.author || "—"}</p>}
          {removed ? (
            <p className={`text-sm italic ${mine ? "text-white/80" : "text-muted"}`}>
              {m.state === "deleted" ? t.deleted : t.hidden}
            </p>
          ) : (
            <p className="whitespace-pre-wrap break-words text-sm">
              <RichText text={m.body} openLabel={lang === "en" ? "Open" : "Ouvrir"} />
            </p>
          )}
          {m.files.length > 0 && (
            <ul className="mt-1 flex flex-wrap gap-2 text-xs">
              {m.files.map((f) => (
                <li key={f.id} className={`rounded border px-2 py-0.5 ${mine ? "border-white/40" : ""}`}>
                  📎 {f.name}
                </li>
              ))}
            </ul>
          )}
          <p className={`mt-0.5 flex justify-end gap-1 text-[11px] ${mine ? "text-white/75" : "text-muted"}`}>
            {m.is_pinned && <span aria-label="pinned">📌</span>}
            {m.state === "edited" && <span>({t.edited})</span>}
            <span>{time(m.created_at, lang)}</span>
          </p>
        </div>
        <div className={`mt-0.5 flex flex-wrap items-center gap-1 text-xs ${mine ? "justify-end" : ""}`}>
          {Object.entries(m.reactions).map(([e, n]) => (
            <button
              key={e}
              type="button"
              className="rounded-full border border-line bg-surface px-2"
              onClick={() => onReact(m, e)}
            >
              {e} {n}
            </button>
          ))}
          {!removed && (
            <span className="invisible flex gap-1 group-hover:visible group-focus-within:visible">
              {QUICK.map((e) => (
                <button
                  key={e}
                  type="button"
                  className="rounded px-1 hover:bg-black/10"
                  aria-label={e}
                  onClick={() => onReact(m, e)}
                >
                  {e}
                </button>
              ))}
              {onThread && (
                <button type="button" className="rounded px-1 underline" onClick={() => onThread(m)}>
                  {t.reply}
                </button>
              )}
              {mine && (
                <button type="button" className="rounded px-1 text-red-700 underline" onClick={() => onDelete(m)}>
                  {t.delete}
                </button>
              )}
            </span>
          )}
          {onThread && m.reply_count > 0 && (
            <button type="button" className="text-blue-700 underline" onClick={() => onThread(m)}>
              {m.reply_count} {t.replies}
            </button>
          )}
        </div>
      </div>
    </li>
  );
}

/** `@` + the start of the AI's handle at the end of the text: the composer offers to complete it (module 140). */
const AI_TYPING = /(^|\s)@(i|ia|a|ai)?$/i;

function Composer({
  placeholder,
  disabled,
  onSend,
  lang,
}: {
  placeholder: string;
  disabled: boolean;
  onSend: (text: string) => Promise<void>;
  lang: "fr" | "en";
}) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const area = useRef<HTMLTextAreaElement>(null);
  const suggest = AI_TYPING.test(text);
  const tagAi = () => {
    setText((v) =>
      AI_TYPING.test(v) ? v.replace(AI_TYPING, "$1@IA ") : `${v}${v && !v.endsWith(" ") ? " " : ""}@IA `,
    );
    area.current?.focus();
  };
  const aiLabel = lang === "en" ? "Tag the AI and give it a task" : "Taguer l'IA et lui confier une tâche";
  const send = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    try {
      await onSend(text);
      setText("");
    } finally {
      setBusy(false);
    }
  };
  return (
    <form
      className="relative flex gap-2 border-t p-2"
      onSubmit={(e) => {
        e.preventDefault();
        void send();
      }}
    >
      {suggest && !disabled && (
        <div
          role="listbox"
          aria-label={aiLabel}
          className="absolute bottom-full start-2 mb-1 rounded-md border border-line bg-surface p-1 shadow-lg"
        >
          <button
            type="button"
            role="option"
            aria-selected
            className="flex items-center gap-2 rounded px-2 py-1 text-sm hover:bg-brand-subtle"
            onMouseDown={(e) => e.preventDefault()}
            onClick={tagAi}
          >
            <Sparkles className="size-4 text-brand" aria-hidden />
            <span className="font-medium">@IA</span>
            <span className="text-xs text-muted">{aiLabel}</span>
          </button>
        </div>
      )}
      <button
        type="button"
        className="btn btn-secondary px-2"
        disabled={disabled}
        title={aiLabel}
        aria-label={aiLabel}
        onClick={tagAi}
      >
        <Sparkles className="size-4" aria-hidden />
      </button>
      <textarea
        ref={area}
        className="input min-h-10 flex-1 resize-none"
        rows={2}
        value={text}
        disabled={disabled}
        placeholder={placeholder}
        aria-label={placeholder}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (suggest && (e.key === "Tab" || e.key === "Enter")) {
            e.preventDefault();
            tagAi();
            return;
          }
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            void send();
          }
        }}
      />
      <button type="submit" className="btn btn-primary" disabled={disabled || busy || !text.trim()} aria-label="Send">
        <Send className="size-4" aria-hidden />
      </button>
    </form>
  );
}

export function ChatApp({
  entityId,
  lang,
  initialChannel,
}: {
  entityId: number;
  lang: "fr" | "en";
  initialChannel: number | null;
}) {
  const t = TEXT[lang];
  const [feed, setFeed] = useState<Feed | null>(null);
  const [active, setActive] = useState<number | null>(initialChannel);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [thread, setThread] = useState<Msg | null>(null);
  const [replies, setReplies] = useState<Msg[]>([]);
  const [error, setError] = useState("");
  const [panel, setPanel] = useState<"" | "browse" | "new">("");
  const [browse, setBrowse] = useState<Channel[]>([]);
  const [people, setPeople] = useState<Person[]>([]);
  const [picked, setPicked] = useState<Person[]>([]);
  const [status, setStatus] = useState("available");
  // Phones: the list of conversations or one conversation, never both side by side.
  const [phoneList, setPhoneList] = useState(true);
  const lastId = useRef(0);
  const bottom = useRef<HTMLDivElement>(null);

  const load = useCallback(
    async (channel: number | null, since = 0) => {
      const data = await call<Feed>("feed", { query: { entity: entityId, channel, since: since || null } });
      setFeed(data);
      if (channel) {
        if (since) {
          if (data.messages.length)
            setMessages((prev) => [...prev, ...data.messages.filter((m) => !prev.some((p) => p.id === m.id))]);
        } else {
          setMessages(data.messages);
        }
        const max = data.messages.reduce((n, m) => Math.max(n, m.id), since);
        if (max > lastId.current) {
          lastId.current = max;
          if (data.channel?.is_member)
            void call("channels/" + channel + "/mark-read", { body: {} }).catch(() => undefined);
        }
      }
      setError("");
      return data;
    },
    [entityId],
  );

  // First load and polling: every 3 s while visible, every 20 s in the background.
  useEffect(() => {
    let stop = false;
    let timer: ReturnType<typeof setTimeout>;
    lastId.current = 0;
    const tick = async (first: boolean) => {
      try {
        await load(active, first ? 0 : lastId.current);
      } catch (e) {
        if (!stop) setError((e as Error).message);
      }
      if (!stop) timer = setTimeout(() => void tick(false), document.hidden ? 20_000 : 3_000);
    };
    void tick(true);
    return () => {
      stop = true;
      clearTimeout(timer);
    };
  }, [active, load]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [messages.length]);

  const openThread = async (m: Msg) => {
    setThread(m);
    const data = await call<Feed>("feed", { query: { entity: entityId, channel: m.channel_id, parent: m.id } });
    setReplies(data.messages);
  };

  const send = async (text: string, parent?: Msg) => {
    if (!active) return;
    try {
      const m = await call<Msg>("post", {
        body: { entity_id: entityId, channel_id: active, body: text, parent_id: parent?.id ?? null },
      });
      if (parent) {
        setReplies((r) => [...r, m]);
        await load(active, lastId.current);
      } else {
        setMessages((prev) => [...prev, m]);
        lastId.current = Math.max(lastId.current, m.id);
      }
    } catch (e) {
      setError((e as Error).message);
      throw e;
    }
  };

  const react = async (m: Msg, emoji: string) => {
    try {
      const r = await call<{ result: Record<string, number> }>(`messages/${m.id}/react`, { body: { emoji } });
      const upd = (list: Msg[]) => list.map((x) => (x.id === m.id ? { ...x, reactions: r.result } : x));
      setMessages(upd);
      setReplies(upd);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const remove = async (m: Msg) => {
    try {
      await call(`messages/${m.id}/delete-message`, { body: {} });
      const upd = (list: Msg[]) =>
        list.map((x) => (x.id === m.id ? { ...x, body: "", state: "deleted" as const, files: [] } : x));
      setMessages(upd);
      setReplies(upd);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const showBrowse = async () => {
    setPanel("browse");
    setBrowse((await call<{ channels: Channel[] }>("browse", { query: { entity: entityId } })).channels);
  };
  const join = async (c: Channel) => {
    await call(`channels/${c.id}/join`, { body: {} });
    setPanel("");
    setActive(c.id);
  };
  const findPeople = async (q: string) => {
    setPeople((await call<{ people: Person[] }>("people", { query: { entity: entityId, q } })).people);
  };
  const startChat = async () => {
    try {
      const c = await call<{ id: number }>("open", {
        body: { entity_id: entityId, user_ids: picked.map((p) => p.id) },
      });
      setPanel("");
      setPicked([]);
      setActive(c.id);
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const changeStatus = async (s: string) => {
    setStatus(s);
    await call("me/presence", { body: { entity_id: entityId, state: s } }).catch(() => undefined);
  };

  const channels = feed?.channels ?? [];
  const named = channels.filter((c) => !["direct", "group"].includes(c.kind));
  const convs = channels.filter((c) => ["direct", "group"].includes(c.kind));
  const current = feed?.channel;

  const item = (c: Channel) => (
    <li key={c.id}>
      <button
        type="button"
        onClick={() => {
          setThread(null);
          setActive(c.id);
        }}
        aria-current={active === c.id ? "page" : undefined}
        className={`flex w-full items-center gap-2 rounded px-2 py-1 text-left text-sm hover:bg-black/5 ${active === c.id ? "bg-black/10 font-semibold" : ""} ${c.unread && !c.muted ? "font-semibold" : ""} ${c.muted ? "opacity-60" : ""}`}
      >
        {icon(c.kind)}
        <span className="flex-1 truncate">{c.name || "—"}</span>
        {!!c.mentions && <span className="rounded-full bg-red-600 px-1.5 text-xs text-white">@{c.mentions}</span>}
        {!!c.unread && !c.mentions && !c.muted && (
          <span className="rounded-full bg-blue-600 px-1.5 text-xs text-white">{c.unread}</span>
        )}
      </button>
    </li>
  );

  return (
    <div
      className="grid h-[calc(100dvh-11rem)] grid-cols-1 overflow-hidden md:h-[calc(100vh-7rem)] md:grid-cols-[16rem_1fr]"
      data-testid="chat"
      onClickCapture={(e) => {
        // A conversation or a panel chosen in the list opens it full screen on a phone.
        if (phoneList && (e.target as HTMLElement).closest("aside li button, aside section > div button"))
          setPhoneList(false);
      }}
    >
      <aside className={`flex flex-col gap-3 overflow-y-auto border-r p-2 ${phoneList ? "" : "max-md:hidden"}`}>
        <label className="text-xs text-muted">
          <select
            className="input mt-1 w-full"
            value={status}
            onChange={(e) => void changeStatus(e.target.value)}
            aria-label="status"
          >
            {(["available", "away", "busy"] as const).map((s) => (
              <option key={s} value={s}>
                {t.status[s]}
              </option>
            ))}
          </select>
        </label>
        <section>
          <div className="flex items-center justify-between px-2 text-xs font-semibold uppercase text-muted">
            {t.channels}
            <button type="button" onClick={() => void showBrowse()} aria-label={t.browse} title={t.browse}>
              <Search className="size-4" />
            </button>
          </div>
          <ul>{named.map(item)}</ul>
        </section>
        <section>
          <div className="flex items-center justify-between px-2 text-xs font-semibold uppercase text-muted">
            {t.discussions}
            <button
              type="button"
              onClick={() => {
                setPanel("new");
                void findPeople("");
              }}
              aria-label={t.newChat}
              title={t.newChat}
            >
              <Plus className="size-4" />
            </button>
          </div>
          <ul>{convs.map(item)}</ul>
        </section>
      </aside>

      <div
        className={`grid grid-cols-1 overflow-hidden ${thread ? "md:grid-cols-[1fr_22rem]" : ""} ${phoneList ? "max-md:hidden" : ""}`}
      >
        <main className={`flex min-h-0 flex-col ${thread ? "max-md:hidden" : ""}`}>
          <button
            type="button"
            onClick={() => setPhoneList(true)}
            className="flex min-h-11 items-center gap-1 border-b px-3 text-sm font-medium text-brand md:hidden"
          >
            ← Conversations
          </button>
          {error && (
            <p role="alert" className="bg-red-50 px-3 py-1 text-sm text-red-800">
              {error}
            </p>
          )}
          {panel === "browse" && (
            <section className="border-b p-3">
              <div className="mb-2 flex justify-between">
                <h2 className="font-semibold">{t.browse}</h2>
                <button type="button" onClick={() => setPanel("")} aria-label={t.close}>
                  <X className="size-4" />
                </button>
              </div>
              {browse.length === 0 ? (
                <p className="text-sm text-muted">{t.noChannel}</p>
              ) : (
                <ul className="grid gap-1">
                  {browse.map((c) => (
                    <li key={c.id} className="flex items-center gap-2 text-sm">
                      {icon(c.kind)}
                      <span className="font-medium">{c.name}</span>
                      <span className="flex-1 truncate text-muted">{c.topic}</span>
                      <button type="button" className="btn" onClick={() => void join(c)}>
                        {t.join}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
          {panel === "new" && (
            <section className="border-b p-3">
              <div className="mb-2 flex justify-between">
                <h2 className="font-semibold">{t.newChat}</h2>
                <button type="button" onClick={() => setPanel("")} aria-label={t.close}>
                  <X className="size-4" />
                </button>
              </div>
              <input
                className="input w-full"
                placeholder={t.search}
                aria-label={t.search}
                onChange={(e) => void findPeople(e.target.value)}
              />
              <div className="my-2 flex flex-wrap gap-1">
                {picked.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    className="rounded-full border px-2 text-sm"
                    onClick={() => setPicked(picked.filter((x) => x.id !== p.id))}
                  >
                    {p.name} ×
                  </button>
                ))}
              </div>
              <ul className="max-h-40 overflow-y-auto">
                {people
                  .filter((p) => !picked.some((x) => x.id === p.id))
                  .map((p) => (
                    <li key={p.id}>
                      <button
                        type="button"
                        className="w-full rounded px-2 py-1 text-left text-sm hover:bg-black/5"
                        onClick={() => setPicked([...picked, p])}
                      >
                        {p.name} <span className="text-muted">@{p.username}</span>
                      </button>
                    </li>
                  ))}
              </ul>
              <button
                type="button"
                className="btn btn-primary mt-2"
                disabled={!picked.length}
                onClick={() => void startChat()}
              >
                {t.start}
              </button>
            </section>
          )}
          {!active || !current ? (
            <p className="m-auto text-muted">{t.choose}</p>
          ) : (
            <>
              <header className="border-b px-3 py-2">
                <h1 className="flex items-center gap-2 text-lg font-semibold">
                  {icon(current.kind as Channel["kind"])}{" "}
                  {channels.find((c) => c.id === current.id)?.name || current.name}
                </h1>
                {current.topic && <p className="text-sm text-muted">{current.topic}</p>}
              </header>
              <ol className="flex-1 overflow-y-auto py-2" aria-live="polite">
                {messages.length === 0 && <li className="p-6 text-center text-muted">{t.empty}</li>}
                {messages.map((m) => (
                  <MessageView
                    key={m.id}
                    m={m}
                    me={feed?.me ?? 0}
                    lang={lang}
                    onReact={react}
                    onThread={openThread}
                    onDelete={remove}
                  />
                ))}
                <div ref={bottom} />
              </ol>
              {current.is_member && thread ? (
                // One input at a time: while a thread is open, typing happens in the thread.
                <div className="flex items-center justify-between gap-2 border-t px-3 py-2 text-sm text-muted">
                  <span>{lang === "en" ? "You are replying in a thread." : "Vous répondez dans un fil."}</span>
                  <button type="button" className="btn-secondary" onClick={() => setThread(null)}>
                    {lang === "en" ? "Back to the channel" : "Revenir au canal"}
                  </button>
                </div>
              ) : current.is_member ? (
                <Composer
                  placeholder={current.can_post ? t.write : t.readOnly}
                  disabled={!current.can_post}
                  onSend={(x) => send(x)}
                  lang={lang}
                />
              ) : (
                <div className="border-t p-2 text-center">
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => void join({ id: current.id, kind: "public", name: current.name })}
                  >
                    {t.join}
                  </button>
                </div>
              )}
            </>
          )}
        </main>
        {thread && (
          <aside className="flex min-h-0 flex-col border-l">
            <div className="flex items-center justify-between border-b px-3 py-2">
              <h2 className="font-semibold">{t.thread}</h2>
              <button type="button" onClick={() => setThread(null)} aria-label={t.close}>
                <X className="size-4" />
              </button>
            </div>
            <ol className="flex-1 overflow-y-auto py-2">
              <MessageView m={thread} me={feed?.me ?? 0} lang={lang} onReact={react} onDelete={remove} />
              <li className="mx-3 my-1 border-t" aria-hidden />
              {replies.map((m) => (
                <MessageView key={m.id} m={m} me={feed?.me ?? 0} lang={lang} onReact={react} onDelete={remove} />
              ))}
            </ol>
            {current?.is_member && (
              <Composer
                placeholder={t.reply}
                disabled={current.status !== "active"}
                onSend={(x) => send(x, thread)}
                lang={lang}
              />
            )}
          </aside>
        )}
      </div>
    </div>
  );
}
