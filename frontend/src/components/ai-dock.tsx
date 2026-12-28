"use client";

import { usePathname } from "next/navigation";
import { createPortal } from "react-dom";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ArrowLeft, ArrowUp, Bot, Check, FileText, History, Maximize2, Mic, MicOff, Minimize2, Plus, Sparkles, Trash2, Volume2, X } from "lucide-react";

import { DEFAULT_SIGNS, MentionInput, type Signs } from "@/components/mention-input";
import { RichText } from "@/components/rich-text";

type Lang = "fr" | "en";
type Msg = { id: number; role: "user" | "assistant" | "tool"; content: string };
type Pending = { id: number; tool: string; access: string; arguments: { command?: string } & Record<string, unknown> };
type Conversation = { id: number; messages: Msg[]; pending: Pending[] };
type Summary = {
  id: number;
  title: string;
  category?: string;
  summary?: string;
  updated_at?: string;
  origin?: { source?: string } | null;
};

const TEXT = {
  fr: {
    open: "Assistant IA",
    link: "Ouvrir",
    close: "Fermer l'assistant",
    fresh: "Nouvelle conversation",
    wide: "Agrandir",
    narrow: "Réduire",
    agents: "Agents programmés",
    placeholder: "Demandez ou faites agir l'IA… (Entrée pour envoyer, Maj+Entrée pour aller à la ligne)",
    send: "Envoyer",
    attach: "Joindre des fichiers",
    dictate: "Dicter",
    stopDictate: "Arrêter la dictée",
    unattach: "Retirer",
    confirm: "Confirmer",
    refuse: "Refuser",
    action: "Action à confirmer",
    thinking: "L'IA travaille…",
    readAloud: "Lire à voix haute",
    hello:
      "Je peux lire et agir dans vos applications avec vos droits : « classe ce document dans le plan », « planifie une réunion demain à 9 h », « combien de tâches en retard ? ». Chaque modification vous est soumise avant d'être faite.",
    error: "Erreur réseau",
    history: "Historique",
    back: "Revenir à la conversation",
    search: "Rechercher dans l'historique…",
    none: "Aucune conversation.",
    untitled: "Sans titre",
    remove: "Supprimer",
    removeAsk: "Supprimer cette conversation ?",
    removeMany: "Supprimer les conversations sélectionnées ?",
    selected: "sélectionnée(s)",
    exportSel: "Exporter",
    printSel: "Imprimer",
    cancelSel: "Annuler",
    selectHint: "Appui long sur une conversation pour en sélectionner plusieurs.",
    removeThis: "Supprimer cette conversation",
    you: "Vous",
    ai: "Assistant",
    mention: "mention",
  },
  en: {
    open: "AI assistant",
    link: "Open",
    close: "Close the assistant",
    fresh: "New conversation",
    wide: "Expand",
    narrow: "Shrink",
    agents: "Scheduled agents",
    placeholder: "Ask or let the AI act… (Enter to send, Shift+Enter for a new line)",
    send: "Send",
    attach: "Attach files",
    dictate: "Dictate",
    stopDictate: "Stop dictation",
    unattach: "Remove",
    confirm: "Confirm",
    refuse: "Refuse",
    action: "Action to confirm",
    thinking: "The AI is working…",
    readAloud: "Read aloud",
    hello:
      "I can read and act in your apps with your rights: “file this document”, “schedule a meeting tomorrow at 9”, “how many overdue tasks?”. Every change is submitted to you first.",
    error: "Network error",
    history: "History",
    back: "Back to the conversation",
    search: "Search the history…",
    none: "No conversation.",
    untitled: "Untitled",
    remove: "Delete",
    removeAsk: "Delete this conversation?",
    removeMany: "Delete the selected conversations?",
    selected: "selected",
    exportSel: "Export",
    printSel: "Print",
    cancelSel: "Cancel",
    selectHint: "Long-press a conversation to select several.",
    removeThis: "Delete this conversation",
    you: "You",
    ai: "Assistant",
    mention: "mention",
  },
};

const PAGE = /^\[page: [^\]]*\]\n/;

const WIDE_KEY = "omni.ai.wide";
const wideStore = {
  subscribe(fn: () => void) {
    window.addEventListener("omni-ai-wide", fn);
    return () => window.removeEventListener("omni-ai-wide", fn);
  },
  get: () => localStorage.getItem(WIDE_KEY) === "1",
  set(value: boolean) {
    localStorage.setItem(WIDE_KEY, value ? "1" : "0");
    window.dispatchEvent(new Event("omni-ai-wide"));
  },
};

/** Whether the panel is open, kept across pages and visits (the server always renders it closed). */
const OPEN_KEY = "omni.ai.open";
export const openStore = {
  subscribe(fn: () => void) {
    window.addEventListener("storage", fn);
    window.addEventListener("omni-ai-open", fn);
    return () => {
      window.removeEventListener("storage", fn);
      window.removeEventListener("omni-ai-open", fn);
    };
  },
  get: () => localStorage.getItem(OPEN_KEY) === "1",
  set(value: boolean) {
    localStorage.setItem(OPEN_KEY, value ? "1" : "0");
    window.dispatchEvent(new Event("omni-ai-open"));
  },
};

async function call(path: string, body?: unknown, method?: "PATCH" | "DELETE") {
  const res = await fetch(`/ai-dock/api/${path}`, {
    method: method ?? (body === undefined ? "GET" : "POST"),
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { ok: res.ok, status: res.status, data: await res.json().catch(() => ({})) };
}

/** Button of the top bar and the side panel it opens: the screen splits, the AI acts with the user's rights. */
/** The part of the browser's speech recognition used for dictation. */
type SpeechRec = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: (e: { resultIndex: number; results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
  onend: () => void;
  start: () => void;
  stop: () => void;
};

export function AiDock({ entityId, lang }: { entityId: number; lang: Lang }) {
  const t = TEXT[lang];
  const pathname = usePathname();
  const open = useSyncExternalStore(openStore.subscribe, openStore.get, () => false);
  const setOpen = (value: boolean) => openStore.set(value);
  const [conv, setConv] = useState<Conversation | null>(null);
  const [text, setText] = useState("");
  // Mention symbols of the entity (P13 / P14 of module 8), read once.
  const [signs, setSigns] = useState<Signs>(DEFAULT_SIGNS);
  useEffect(() => {
    let live = true;
    void call(`mentions?entity=${entityId}&kind=signs`).then((r) => {
      if (live && r.ok && r.data.signs) setSigns(r.data.signs as Signs);
    });
    return () => {
      live = false;
    };
  }, [entityId]);
  // Voice of the answers (add-on ai_voice): offered only where it is on, read by the browser.
  const [voice, setVoice] = useState<{ enabled: boolean; auto_read: boolean; rate: number }>({
    enabled: false,
    auto_read: false,
    rate: 1,
  });
  useEffect(() => {
    let live = true;
    void call(`voice?entity=${entityId}`).then((r) => {
      if (live && r.ok && r.data.enabled) setVoice(r.data as typeof voice);
    });
    return () => {
      live = false;
    };
  }, [entityId]);
  const speak = useCallback(
    (raw: string) => {
      if (!("speechSynthesis" in window)) return;
      const said = raw
        .replace(PAGE, "")
        .replace(/```[\s\S]*?```/g, " ")
        .replace(/https?:\/\/\S+|\/[a-z][\w/-]*\/\d+/gi, " ")
        .replace(/[@_#*`[\]]+/g, " ");
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(said);
      u.lang = lang === "fr" ? "fr-FR" : "en-US";
      u.rate = Math.min(Math.max(voice.rate || 1, 0.5), 2);
      window.speechSynthesis.speak(u);
    },
    [lang, voice.rate],
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [past, setPast] = useState<Summary[] | null>(null);
  // Multi-selection of the history, started by a long press (or right click): delete, export, print.
  const [selected, setSelected] = useState<number[] | null>(null);
  const press = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pressed = useRef(false);
  // « Agrandir »: the assistant covers the page, ChatGPT / Claude style (history on the left, chat centred).
  const wide = useSyncExternalStore(wideStore.subscribe, wideStore.get, () => false);
  const [query, setQuery] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const key = `omni.ai.conversation.${entityId}`;

  useEffect(() => {
    document.documentElement.classList.toggle("ai-open", open && !wide);
  }, [open, wide]);
  // The wide view always shows the history in its left column.
  useEffect(() => {
    if (open && wide) void loadHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, wide]);
  const list = wide ? null : past; // the narrow panel swaps chat and history
  const historyList = (
    <div className={`overflow-y-auto p-3 text-sm ${wide ? "flex-1" : "flex-1"}`}>
      <form
        role="search"
        className="mb-3"
        onSubmit={(e) => {
          e.preventDefault();
          void loadHistory();
        }}
      >
        <input
          className="input w-full text-sm"
          value={query}
          placeholder={t.search}
          aria-label={t.search}
          onChange={(e) => setQuery(e.target.value)}
        />
      </form>
      {selected ? (
        <div className="sticky top-0 z-10 mb-2 flex flex-wrap items-center gap-1 rounded border border-line bg-surface p-2">
          <span className="me-auto text-xs font-semibold">
            {selected.length} {t.selected}
          </span>
          <button
            type="button"
            className="btn-secondary px-2 py-1 text-xs text-danger"
            disabled={!selected.length}
            onClick={() => void removeIds(selected, t.removeMany)}
          >
            <Trash2 className="size-3" aria-hidden /> {t.remove}
          </button>
          <button
            type="button"
            className="btn-secondary px-2 py-1 text-xs"
            disabled={!selected.length}
            onClick={() => void exportSelected()}
          >
            {t.exportSel}
          </button>
          <button
            type="button"
            className="btn-secondary px-2 py-1 text-xs"
            disabled={!selected.length}
            onClick={() => void printSelected()}
          >
            {t.printSel}
          </button>
          <button type="button" className="btn-secondary border-0 px-2 py-1 text-xs" onClick={() => setSelected(null)}>
            {t.cancelSel}
          </button>
        </div>
      ) : (
        (past ?? []).length > 1 && <p className="mb-2 text-xs text-muted">{t.selectHint}</p>
      )}
      {!(past ?? []).length && <p className="text-muted">{t.none}</p>}
      <ul className="divide-y divide-line">
        {(past ?? []).map((c) => {
          const on = selected?.includes(c.id) ?? false;
          const stop = () => {
            if (press.current) clearTimeout(press.current);
            press.current = null;
          };
          return (
            <li key={c.id} className={`flex items-start gap-2 py-2 ${on ? "bg-brand-subtle" : ""}`}>
              {selected && (
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={on}
                  aria-label={c.title || t.untitled}
                  onChange={() => setSelected(on ? selected.filter((x) => x !== c.id) : [...selected, c.id])}
                />
              )}
              <button
                type="button"
                className="flex-1 select-none text-start"
                onPointerDown={() => {
                  pressed.current = false;
                  press.current = setTimeout(() => {
                    pressed.current = true;
                    setSelected((cur) => (cur ? (cur.includes(c.id) ? cur : [...cur, c.id]) : [c.id]));
                  }, 500);
                }}
                onPointerUp={stop}
                onPointerLeave={stop}
                onContextMenu={(e) => {
                  e.preventDefault();
                  setSelected((cur) => (cur ? (cur.includes(c.id) ? cur : [...cur, c.id]) : [c.id]));
                }}
                onClick={() => {
                  if (pressed.current) return; // the long press already selected it
                  if (selected) setSelected(on ? selected.filter((x) => x !== c.id) : [...selected, c.id]);
                  else void reopen(c.id);
                }}
              >
                <span className={`block font-medium ${conv?.id === c.id ? "text-brand" : ""}`}>
                  {c.title || t.untitled}
                </span>
                <span className="block text-xs text-muted">
                  {[c.category, c.origin?.source && `${t.mention} ${c.origin.source}`, c.updated_at?.slice(0, 10)]
                    .filter(Boolean)
                    .join(" · ")}
                </span>
                {c.summary && <span className="line-clamp-2 block text-xs text-muted">{c.summary}</span>}
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
  useEffect(() => {
    if (!open || conv) return;
    const wanted = new URLSearchParams(window.location.search).get("ai");
    if (wanted && /^\d+$/.test(wanted)) localStorage.setItem(key, wanted);
    const saved = localStorage.getItem(key);
    if (!saved) return;
    void call(`conversations/${saved}`).then(({ ok, data }) => {
      if (ok) setConv(data);
      else localStorage.removeItem(key);
    });
  }, [open, conv, key]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [conv, busy]);

  const show = useCallback(
    (res: { ok: boolean; data: { message?: string } & Partial<Conversation> }) => {
      if (res.ok) {
        setConv(res.data as Conversation);
        setError("");
      } else setError(res.data.message ?? t.error);
    },
    [t.error],
  );

  const [files, setFiles] = useState<{ name: string; content: string }[]>([]);
  const [listening, setListening] = useState(false);
  const recog = useRef<SpeechRec | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const canDictate = useSyncExternalStore(
    () => () => {},
    () => "SpeechRecognition" in window || "webkitSpeechRecognition" in window,
    () => false,
  );

  async function send() {
    const typed = text.trim();
    if ((!typed && !files.length) || busy) return;
    const question = [typed, ...files.map((f) => `[fichier : ${f.name}]\n${f.content}`)].filter(Boolean).join("\n\n");
    setFiles([]);
    setBusy(true);
    setError("");
    setText("");
    let current = conv;
    if (!current) {
      const created = await call("conversations", { entity: entityId, profile: "chat" });
      if (!created.ok) {
        setError(created.data.message ?? t.error);
        setBusy(false);
        return;
      }
      current = created.data as Conversation;
      localStorage.setItem(key, String(current.id));
      setConv(current);
    }
    setConv({ ...current, messages: [...current.messages, { id: -1, role: "user", content: question }] });
    const res = await call(`conversations/${current.id}/messages`, { text: `[page: ${pathname}]\n${question}` });
    show(res);
    if (voice.auto_read && res.ok) {
      const answer = [...((res.data as Conversation).messages ?? [])].reverse().find((m) => m.role === "assistant");
      if (answer?.content) speak(answer.content);
    }
    setBusy(false);
  }

  /** Files joined to the next message: text files are read and sent with it, others by name only. */
  async function attach(list: FileList | null) {
    const read = await Promise.all(
      Array.from(list ?? []).map(async (f) => {
        const textual = f.type.startsWith("text/") || /\.(txt|md|csv|json|xml|html?|log)$/i.test(f.name);
        return { name: f.name, content: textual ? (await f.text()).slice(0, 20000) : `(${f.type || "binaire"}, ${f.size} o)` };
      }),
    );
    setFiles((cur) => [...cur, ...read]);
  }

  /** Dictation by the browser's speech recognition, appended to the text box. */
  function dictate() {
    if (listening) {
      recog.current?.stop();
      return;
    }
    const w = window as unknown as Record<string, unknown>;
    const Ctor = (w.SpeechRecognition ?? w.webkitSpeechRecognition) as (new () => SpeechRec) | undefined;
    if (!Ctor) return;
    const r = new Ctor();
    r.lang = lang === "fr" ? "fr-FR" : "en-US";
    r.interimResults = false;
    r.continuous = true;
    r.onresult = (e) => {
      const said = Array.from(e.results).slice(e.resultIndex).map((x) => x[0].transcript).join(" ");
      setText((cur) => (cur ? `${cur} ${said}` : said).trim());
    };
    r.onend = () => setListening(false);
    recog.current = r;
    r.start();
    setListening(true);
  }

  async function decide(p: Pending, confirm: boolean) {
    setBusy(true);
    show(await call(`tool-calls/${p.id}/decide`, { confirm }));
    setBusy(false);
  }

  /** A new conversation closes the current one: it is summed up and filed in the memory (module 8, RG12). */
  function fresh() {
    if (conv?.messages.length) void call(`conversations/${conv.id}/close`, {});
    localStorage.removeItem(key);
    setConv(null);
    if (wide) void loadHistory();
    else setPast(null);
    setError("");
  }

  async function loadHistory(q = query) {
    const qs = new URLSearchParams({ entity: String(entityId) });
    if (q.trim()) qs.set("q", q.trim());
    const res = await call(`conversations?${qs}`);
    if (res.ok) setPast(Array.isArray(res.data) ? res.data : (res.data.data ?? res.data.results ?? []));
    else setError(res.data.message ?? t.error);
  }

  async function reopen(id: number) {
    const res = await call(`conversations/${id}`);
    if (!res.ok) return setError(res.data.message ?? t.error);
    localStorage.setItem(key, String(id));
    setConv(res.data);
    if (!wide) setPast(null);
  }

  /** Delete one or several conversations (the open one included). */
  async function removeIds(ids: number[], ask: string) {
    if (!ids.length || !window.confirm(ask)) return;
    await Promise.all(ids.map((id) => call(`conversations/${id}`, undefined, "DELETE")));
    if (conv && ids.includes(conv.id)) {
      localStorage.removeItem(key);
      setConv(null);
    }
    setSelected(null);
    void loadHistory();
  }

  /** The selected conversations, in full, as plain text sections (for export and print). */
  async function selection(): Promise<{ title: string; lines: { who: string; text: string }[] }[]> {
    const out = [];
    for (const id of selected ?? []) {
      const r = await call(`conversations/${id}`);
      if (!r.ok) continue;
      const c = r.data as Conversation & { title?: string };
      out.push({
        title: c.title || (past ?? []).find((x) => x.id === id)?.title || t.untitled,
        lines: c.messages
          .filter((m) => m.role !== "tool" && m.content)
          .map((m) => ({ who: m.role === "user" ? t.you : t.ai, text: m.content.replace(PAGE, "") })),
      });
    }
    return out;
  }

  async function exportSelected() {
    const text = (await selection())
      .map((c) => `# ${c.title}\n\n${c.lines.map((l) => `**${l.who}** : ${l.text}`).join("\n\n")}`)
      .join("\n\n---\n\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
    a.download = `conversations-${new Date().toISOString().slice(0, 10)}.md`;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  async function printSelected() {
    const esc = (v: string) => v.replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[ch] ?? ch);
    const body = (await selection())
      .map(
        (c) =>
          `<h1>${esc(c.title)}</h1>` +
          c.lines.map((l) => `<p><b>${esc(l.who)}</b> : ${esc(l.text).replace(/\n/g, "<br>")}</p>`).join(""),
      )
      .join('<hr style="page-break-after:always">');
    const w = window.open("", "_blank");
    if (!w) return;
    w.document.write(
      `<!doctype html><meta charset="utf-8"><title>${esc(t.history)}</title><body style="font-family:sans-serif;max-width:800px;margin:auto">${body}</body>`,
    );
    w.document.close();
    w.print();
  }

  const messages = (conv?.messages ?? []).filter((m) => m.role !== "tool" && m.content);

  return (
    <>
      <button
        type="button"
        className={`ai-top-btn btn-secondary border-0 px-2 ${open ? "bg-white/20" : ""}`}
        aria-label={open ? t.close : t.open}
        aria-expanded={open}
        aria-controls="ai-dock"
        title={t.open}
        onClick={() => setOpen(!open)}
      >
        <Sparkles className="size-4" aria-hidden />
      </button>
      {open &&
        createPortal(
          <aside
            id="ai-dock"
            aria-label={t.open}
            className={`fixed inset-x-0 bottom-0 top-[46px] z-[1020] flex flex-col border-s border-line bg-surface text-fg shadow-xl ${wide ? "" : "md:start-auto md:w-[420px]"}`}
          >
            <header className="flex items-center gap-2 border-b px-3 py-2">
              <Sparkles className="size-4" aria-hidden />
              <h2 className="flex-1 text-sm font-semibold">{list ? t.history : t.open}</h2>
              <button
                type="button"
                className="btn-secondary border-0 px-2"
                title={wide ? t.narrow : t.wide}
                aria-label={wide ? t.narrow : t.wide}
                aria-pressed={wide}
                onClick={() => wideStore.set(!wide)}
              >
                {wide ? <Minimize2 className="size-4" aria-hidden /> : <Maximize2 className="size-4" aria-hidden />}
              </button>
              {!wide && (
                <>
                  <button
                    type="button"
                    className="btn-secondary border-0 px-2"
                    title={past ? t.back : t.history}
                    aria-label={past ? t.back : t.history}
                    aria-pressed={Boolean(past)}
                    onClick={() => (past ? setPast(null) : void loadHistory())}
                  >
                    {past ? <ArrowLeft className="size-4" aria-hidden /> : <History className="size-4" aria-hidden />}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary border-0 px-2"
                    title={t.fresh}
                    aria-label={t.fresh}
                    onClick={fresh}
                  >
                    <Plus className="size-4" aria-hidden />
                  </button>
                </>
              )}
              {conv && !list && (
                <button
                  type="button"
                  className="btn-secondary border-0 px-2"
                  title={t.removeThis}
                  aria-label={t.removeThis}
                  onClick={() => void removeIds([conv.id], t.removeAsk)}
                >
                  <Trash2 className="size-4" aria-hidden />
                </button>
              )}
              <button
                type="button"
                className="btn-secondary border-0 px-2"
                aria-label={t.close}
                onClick={() => setOpen(false)}
              >
                <X className="size-4" aria-hidden />
              </button>
            </header>
            <div className="flex min-h-0 flex-1">
              {wide && (
                <nav aria-label={t.history} className="flex w-72 shrink-0 flex-col border-e border-line bg-canvas">
                  <div className="flex flex-col gap-1 p-3">
                    <button type="button" className="btn-primary justify-start" onClick={fresh}>
                      <Plus className="size-4" aria-hidden /> {t.fresh}
                    </button>
                    <a href="/assistant/agents" className="btn-secondary justify-start">
                      <Bot className="size-4" aria-hidden /> {t.agents}
                    </a>
                  </div>
                  <p className="px-3 pt-2 text-xs font-semibold uppercase tracking-wide text-muted">{t.history}</p>
                  {historyList}
                </nav>
              )}
              {!wide && list && historyList}
              <div className={`flex min-h-0 flex-1 flex-col ${list ? "hidden" : ""}`}>
                <div className="flex-1 overflow-y-auto p-3 text-sm" aria-live="polite">
                  <div className={`space-y-3 ${wide ? "mx-auto max-w-3xl" : ""}`}>
                    {!messages.length && <p className="text-muted">{t.hello}</p>}
                    {messages.map((m) => (
                      <div
                        key={`${m.id}-${m.role}`}
                        className={
                          m.role === "user"
                            ? "ms-8 whitespace-pre-wrap rounded-lg bg-brand-subtle px-3 py-2"
                            : "me-4 whitespace-pre-wrap leading-relaxed"
                        }
                      >
                        <RichText text={m.content.replace(PAGE, "")} openLabel={t.link} signs={signs} />
                        {voice.enabled && m.role === "assistant" && (
                          <button
                            type="button"
                            className="mt-1 text-muted hover:text-fg"
                            title={t.readAloud}
                            aria-label={t.readAloud}
                            onClick={() => speak(m.content)}
                          >
                            <Volume2 className="size-3.5" aria-hidden />
                          </button>
                        )}
                      </div>
                    ))}
                    {conv?.pending.map((p) => (
                      <div key={p.id} className="rounded-lg border border-warning bg-warning-subtle p-3">
                        <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-warning-text">
                          {t.action}
                        </p>
                        <pre className="mb-2 whitespace-pre-wrap break-words font-mono text-xs">
                          {p.arguments.command ?? JSON.stringify(p.arguments, null, 1)}
                        </pre>
                        <div className="flex gap-2">
                          <button
                            type="button"
                            className="btn-primary px-3 py-1 text-xs"
                            disabled={busy}
                            onClick={() => decide(p, true)}
                          >
                            <Check className="size-3" aria-hidden /> {t.confirm}
                          </button>
                          <button
                            type="button"
                            className="btn-secondary px-3 py-1 text-xs"
                            disabled={busy}
                            onClick={() => decide(p, false)}
                          >
                            {t.refuse}
                          </button>
                        </div>
                      </div>
                    ))}
                    {busy && <p className="text-muted">{t.thinking}</p>}
                    {error && (
                      <p role="alert" className="rounded bg-danger-subtle p-2 text-danger-text">
                        {error}
                      </p>
                    )}
                    <div ref={end} />
                  </div>
                </div>
                <form
                  className={`p-2 ${wide ? "mx-auto w-full max-w-3xl" : ""}`}
                  onSubmit={(e) => {
                    e.preventDefault();
                    void send();
                  }}
                >
                  <div className="rounded-2xl border border-line bg-surface shadow-sm focus-within:border-brand">
                    {files.length > 0 && (
                      <ul className="flex flex-wrap gap-1.5 px-3 pt-3">
                        {files.map((f, i) => (
                          <li key={i} className="flex items-center gap-1 rounded-md bg-brand-subtle px-2 py-1 text-xs">
                            <FileText className="size-3.5" aria-hidden />
                            <span className="max-w-40 truncate">{f.name}</span>
                            <button
                              type="button"
                              aria-label={`${t.unattach} ${f.name}`}
                              onClick={() => setFiles((cur) => cur.filter((_, j) => j !== i))}
                            >
                              <X className="size-3" aria-hidden />
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                    <MentionInput
                      value={text}
                      onChange={setText}
                      onSubmit={() => void send()}
                      entityId={entityId}
                      lang={lang}
                      placeholder={t.placeholder}
                      disabled={busy || Boolean(conv?.pending.length)}
                      signs={signs}
                      bare
                    />
                    <div className="flex items-center gap-1 px-2 pb-2">
                      <input
                        ref={picker}
                        type="file"
                        multiple
                        hidden
                        onChange={(e) => {
                          void attach(e.target.files);
                          e.target.value = "";
                        }}
                      />
                      <button
                        type="button"
                        className="rounded-lg p-1.5 text-muted hover:bg-brand-subtle hover:text-ink"
                        aria-label={t.attach}
                        title={t.attach}
                        onClick={() => picker.current?.click()}
                      >
                        <Plus className="size-5" aria-hidden />
                      </button>
                      <span className="ms-1 truncate text-[11px] text-muted">
                        {signs.app} application · {signs.person} {lang === "fr" ? "personne" : "person"}
                      </span>
                      <span className="ms-auto" />
                      {canDictate && (
                        <button
                          type="button"
                          className={`rounded-lg p-1.5 hover:bg-brand-subtle ${listening ? "text-danger-text" : "text-muted hover:text-ink"}`}
                          aria-label={listening ? t.stopDictate : t.dictate}
                          aria-pressed={listening}
                          title={listening ? t.stopDictate : t.dictate}
                          onClick={dictate}
                        >
                          {listening ? <MicOff className="size-5" aria-hidden /> : <Mic className="size-5" aria-hidden />}
                        </button>
                      )}
                      {(text.trim() || files.length > 0) && (
                        <button
                          type="submit"
                          className="btn-primary rounded-lg p-1.5"
                          disabled={busy}
                          aria-label={t.send}
                          title={t.send}
                        >
                          <ArrowUp className="size-5" aria-hidden />
                        </button>
                      )}
                    </div>
                  </div>
                </form>
              </div>
            </div>
          </aside>,
          document.body,
        )}
    </>
  );
}
