"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowDown, ArrowUp, BookOpen, Bot, Check, Copy, Eye, Gauge, Globe, Loader2, Plus, Send, Sparkles, Trash2, Undo2, X } from "lucide-react";

import { loadPage, pageAction, type BlockType, type PageRow } from "./actions";

type PageLite = { id: number; title: string; path: string; status: string };
type Msg = { id: number; role: string; content: string; skills_loaded?: string[] };
type Pending = { id: number; tool: string; access: string; arguments: { command?: string } };
type Conv = { id: number; messages: Msg[]; pending: Pending[] };
type Step = { id: string; text: string; state: "done" | "auto" | "refused" | "error" };

/** The AI may change the draft on its own only with these commands (never publish, never another module). */
const SAFE = /^((do|new|set)\s+website\/(pages|menu|posts|media|components)\b|do\s+website\/sites\s+\d+\s+set_theme\b)/;
const NEVER = /\b(publish|unpublish|schedule|go_online|go_offline|delete|archive)\b/;

function autoApplicable(p: Pending): boolean {
  if (p.tool !== "omni_write") return false;
  const lines = String(p.arguments?.command ?? "")
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"));
  return lines.length > 0 && lines.every((l) => SAFE.test(l) && !NEVER.test(l));
}

async function ai(path: string, body?: unknown): Promise<{ ok: boolean; data: Record<string, unknown> }> {
  const res = await fetch(`/ai-dock/api/${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { ok: res.ok, data: await res.json().catch(() => ({})) };
}

function errorOf(data: Record<string, unknown>): string {
  const errors = data.errors as Record<string, string[]> | undefined;
  return (errors && Object.values(errors).flat().join(" ")) || String(data.message ?? "Erreur");
}

export function Editor({
  entityId,
  site,
  pages,
  initial,
  catalog,
  token,
}: {
  entityId: number;
  site: { id: number; name: string; slug: string; status: string };
  pages: PageLite[];
  initial: PageRow;
  catalog: BlockType[];
  token: string;
}) {
  const router = useRouter();
  const [page, setPage] = useState<PageRow>(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [auto, setAuto] = useState(true);
  const [conv, setConv] = useState<Conv | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [text, setText] = useState("");
  const [thinking, setThinking] = useState(false);
  const [selected, setSelected] = useState<string>("");
  const [frameKey, setFrameKey] = useState(0);
  const end = useRef<HTMLDivElement>(null);
  const key = `omni.website-editor.${entityId}.${site.id}`;

  const frameSrc = `/s/${site.slug}/${page.path}?preview=${encodeURIComponent(token)}&outline=1&v=${page.version}-${frameKey}`;

  async function reload() {
    try {
      setPage(await loadPage(page.id));
      setFrameKey((k) => k + 1);
    } catch {
      /* the next action shows the error */
    }
  }

  async function act(action: string, body: Record<string, unknown> = {}) {
    setBusy(true);
    setError("");
    const r = await pageAction(page.id, action, body);
    setBusy(false);
    if (!r.ok) setError(r.error);
    await reload();
  }

  // Keep the conversation across page reloads (one per site).
  useEffect(() => {
    const saved = Number(localStorage.getItem(key) || 0);
    if (saved) void ai(`conversations/${saved}`).then((r) => r.ok && setConv(r.data as unknown as Conv));
  }, [key]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [conv, steps, thinking]);

  async function ensureConv(): Promise<Conv | null> {
    if (conv) return conv;
    const r = await ai("conversations", { entity: entityId });
    if (!r.ok) {
      setError(errorOf(r.data));
      return null;
    }
    localStorage.setItem(key, String(r.data.id));
    setConv(r.data as unknown as Conv);
    return r.data as unknown as Conv;
  }

  /** opencode-like loop: the AI's draft edits are applied at once in « auto » mode, the preview follows. */
  async function settle(c: Conv) {
    let cur = c;
    for (let guard = 0; guard < 12 && cur.pending?.length; guard++) {
      const p = cur.pending[0];
      if (!(auto && autoApplicable(p))) break;
      setSteps((s) => [...s, { id: `${p.id}`, text: String(p.arguments?.command ?? p.tool), state: "auto" }]);
      const r = await ai(`tool-calls/${p.id}/decide`, { confirm: true });
      if (!r.ok) {
        setError(errorOf(r.data));
        break;
      }
      cur = r.data as unknown as Conv;
      setConv(cur);
      await reload();
    }
    await reload();
  }

  /** Quick actions: the skills are sent by name and injected in full by the server (system prompt of the turn). */
  const QUICK = {
    generate: {
      skills: ["website-generator", "website-design", "website-editor"],
      prompt:
        "Génère le site complet à partir de ce brief : " +
        (text.trim() || `site de « ${site.name} », déduis l'activité de son nom et de ses modules installés`) +
        ". Crée le thème, les composants, les pages et le menu, en brouillon.",
    },
    audit: {
      skills: ["website-design", "ux-law", "website-editor"],
      prompt:
        "Fais l'audit UX de cette page loi par loi (Jakob, Fitts, Hick, Miller, Postel, Peak-End, esthétique-utilisabilité, " +
        "Von Restorff, Tesler, Doherty), puis propose les corrections ; applique-les seulement si je confirme.",
    },
  } as const;

  async function send(mode?: keyof typeof QUICK) {
    const quick = mode ? QUICK[mode] : null;
    const q = quick ? quick.prompt : text.trim();
    if (!q || thinking) return;
    const c = await ensureConv();
    if (!c) return;
    setText("");
    setThinking(true);
    setError("");
    const context =
      `[Éditeur de site — site #${site.id} « ${site.name} », page #${page.id} « ${page.title} » (chemin /${page.path}, ` +
      `version ${page.version})${selected ? `, bloc sélectionné ${selected}` : ""}. ` +
      `Modifie le brouillon de cette page sauf demande contraire.]\n`;
    const skills = quick ? [...quick.skills] : ["website-editor", "website-design"];
    const r = await ai(`conversations/${c.id}/messages`, { text: context + q, skills });
    if (!r.ok) {
      setError(errorOf(r.data));
      setThinking(false);
      return;
    }
    setConv(r.data as unknown as Conv);
    await settle(r.data as unknown as Conv);
    setThinking(false);
  }

  async function decide(p: Pending, confirm: boolean) {
    setThinking(true);
    setSteps((s) => [...s, { id: `${p.id}`, text: String(p.arguments?.command ?? p.tool), state: confirm ? "done" : "refused" }]);
    const r = await ai(`tool-calls/${p.id}/decide`, { confirm });
    if (r.ok) {
      setConv(r.data as unknown as Conv);
      await settle(r.data as unknown as Conv);
    } else setError(errorOf(r.data));
    setThinking(false);
  }

  const messages = (conv?.messages ?? []).filter((m) => m.role === "user" || m.role === "assistant");
  const groups = Array.from(new Set(catalog.map((b) => b.category)));

  return (
    <div className="grid h-[calc(100vh-7.5rem)] grid-cols-1 gap-0 lg:grid-cols-[260px_1fr_380px]">
      {/* Outline */}
      <aside className="flex min-h-0 flex-col border-e border-line bg-surface" aria-label="Structure de la page">
        <div className="border-b border-line p-3">
          <label className="text-xs font-semibold uppercase text-muted" htmlFor="page-pick">
            Page
          </label>
          <select
            id="page-pick"
            className="mt-1 w-full rounded border border-line px-2 py-1 text-sm"
            value={page.id}
            onChange={(e) => router.push(`/website-editor?site=${site.id}&page=${e.target.value}`)}
          >
            {pages.map((p) => (
              <option key={p.id} value={p.id}>
                {p.title} — /{p.path} {p.status !== "published" ? "(brouillon)" : ""}
              </option>
            ))}
          </select>
          <p className="mt-2 text-xs text-muted">
            Version {page.version} · {page.status === "published" ? "en ligne" : page.status}
          </p>
          <div className="mt-2 flex gap-2">
            <button type="button" className="flex items-center gap-1 rounded border border-line px-2 py-1 text-xs" onClick={() => act("undo")} disabled={busy}>
              <Undo2 className="size-3.5" aria-hidden /> Annuler
            </button>
            <button
              type="button"
              className="flex items-center gap-1 rounded bg-primary px-2 py-1 text-xs text-white"
              onClick={() => act("publish")}
              disabled={busy}
            >
              <Globe className="size-3.5" aria-hidden /> Publier
            </button>
          </div>
        </div>
        <ol className="min-h-0 flex-1 overflow-y-auto p-2 text-sm">
          {page.blocks.map((b, i) => {
            const label = catalog.find((c) => c.type === b.type)?.label ?? b.type;
            const title = String(b.data?.title ?? b.data?.body ?? b.data?.text ?? "");
            return (
              <li
                key={b.id}
                className={`group mb-1 rounded border px-2 py-1.5 ${selected === b.id ? "border-primary bg-primary/5" : "border-line"}`}
              >
                <button type="button" className="w-full text-start" onClick={() => setSelected(selected === b.id ? "" : b.id)}>
                  <span className="font-medium">{label}</span>
                  {title && <span className="block truncate text-xs text-muted">{title}</span>}
                </button>
                <div className="mt-1 flex gap-1 opacity-60 group-hover:opacity-100">
                  <button type="button" aria-label="Monter" disabled={i === 0 || busy} onClick={() => act("move_block", { block: b.id, direction: "up" })}>
                    <ArrowUp className="size-3.5" />
                  </button>
                  <button
                    type="button"
                    aria-label="Descendre"
                    disabled={i === page.blocks.length - 1 || busy}
                    onClick={() => act("move_block", { block: b.id, direction: "down" })}
                  >
                    <ArrowDown className="size-3.5" />
                  </button>
                  <button type="button" aria-label="Dupliquer" disabled={busy} onClick={() => act("duplicate_block", { block: b.id })}>
                    <Copy className="size-3.5" />
                  </button>
                  <button type="button" aria-label="Supprimer" disabled={busy} onClick={() => act("remove_block", { block: b.id })}>
                    <Trash2 className="size-3.5" />
                  </button>
                </div>
              </li>
            );
          })}
        </ol>
        <div className="border-t border-line p-2">
          <label className="sr-only" htmlFor="add-block">
            Ajouter un bloc
          </label>
          <select
            id="add-block"
            className="w-full rounded border border-line px-2 py-1 text-sm"
            value=""
            disabled={busy}
            onChange={(e) => e.target.value && act("add_block", { type: e.target.value, ...(selected ? { after: selected } : {}) })}
          >
            <option value="">＋ Ajouter un bloc{selected ? " après la sélection" : ""}…</option>
            {groups.map((g) => (
              <optgroup key={g} label={g}>
                {catalog
                  .filter((b) => b.category === g)
                  .map((b) => (
                    <option key={b.type} value={b.type}>
                      {b.label}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
          {error && (
            <p role="alert" className="mt-2 text-xs text-red-700">
              {error}
            </p>
          )}
        </div>
      </aside>

      {/* Live preview of the draft */}
      <section className="flex min-h-0 flex-col bg-gray-100" aria-label="Aperçu du brouillon">
        <div className="flex items-center gap-2 border-b border-line bg-surface px-3 py-1.5 text-xs text-muted">
          <Eye className="size-3.5" aria-hidden /> Aperçu en direct du brouillon — /{page.path}
          {(busy || thinking) && <Loader2 className="ms-auto size-3.5 animate-spin" aria-label="Mise à jour" />}
        </div>
        <iframe key={frameSrc} title="Aperçu du site" src={frameSrc} className="min-h-0 w-full flex-1 border-0 bg-white" />
      </section>

      {/* AI editor */}
      <aside className="flex min-h-0 flex-col border-s border-line bg-surface" aria-label="Éditeur IA">
        <div className="flex items-center gap-2 border-b border-line px-3 py-2">
          <Bot className="size-4 text-primary" aria-hidden />
          <span className="font-semibold">Éditeur IA</span>
          <label className="ms-auto flex items-center gap-1 text-xs">
            <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} />
            Appliquer directement
          </label>
        </div>
        <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3 text-sm">
          {!messages.length && (
            <div className="text-muted">
              <p>Décrivez ce que vous voulez, l&apos;IA modifie le brouillon et l&apos;aperçu suit en direct :</p>
              <ul className="mt-2 list-disc ps-5">
                <li>« Crée une page d&apos;accueil pour une boulangerie à Douala »</li>
                <li>« Raccourcis le titre de la bannière et passe le site en vert »</li>
                <li>« Ajoute une FAQ de 5 questions sur la livraison »</li>
              </ul>
              <p className="mt-2 text-xs">Rien n&apos;est publié sans votre accord. « Annuler » revient à la version précédente.</p>
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={m.role === "user" ? "ms-6 rounded-lg bg-primary/10 p-2" : "me-2"}>
              <p className="whitespace-pre-wrap">{m.role === "user" ? m.content.replace(/^\[Éditeur de site[^\]]*\]\n/, "") : m.content}</p>
              {m.role === "user" && (m.skills_loaded?.length ?? 0) > 0 && (
                <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                  <BookOpen className="size-3" aria-hidden /> Compétences chargées : {m.skills_loaded!.join(", ")}
                </p>
              )}
            </div>
          ))}
          {steps.length > 0 && (
            <ol className="space-y-1 font-mono text-xs">
              {steps.slice(-12).map((s, i) => (
                <li key={`${s.id}-${i}`} className="flex gap-1 rounded bg-gray-50 px-2 py-1">
                  <span aria-hidden>{s.state === "refused" ? "✗" : "✎"}</span>
                  <span className="truncate" title={s.text}>
                    {s.text}
                  </span>
                </li>
              ))}
            </ol>
          )}
          {conv?.pending?.map((p) => (
            <div key={p.id} className="rounded border border-amber-300 bg-amber-50 p-2">
              <p className="text-xs font-semibold">L&apos;IA demande à exécuter :</p>
              <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap text-xs">{String(p.arguments?.command ?? JSON.stringify(p.arguments))}</pre>
              <div className="mt-2 flex gap-2">
                <button type="button" className="flex items-center gap-1 rounded bg-primary px-2 py-1 text-xs text-white" onClick={() => decide(p, true)}>
                  <Check className="size-3.5" aria-hidden /> Accepter
                </button>
                <button type="button" className="flex items-center gap-1 rounded border border-line px-2 py-1 text-xs" onClick={() => decide(p, false)}>
                  <X className="size-3.5" aria-hidden /> Refuser
                </button>
              </div>
            </div>
          ))}
          {thinking && (
            <p className="flex items-center gap-2 text-muted">
              <Loader2 className="size-4 animate-spin" aria-hidden /> L&apos;IA travaille…
            </p>
          )}
          <div ref={end} />
        </div>
        <div className="flex flex-wrap gap-2 border-t border-line px-2 pt-2">
          <button
            type="button"
            disabled={thinking}
            onClick={() => void send("generate")}
            className="inline-flex items-center gap-1 rounded bg-primary px-2 py-1 text-xs font-medium text-white"
            title="Décrivez l'activité dans la zone de texte (facultatif), puis cliquez : l'IA crée thème, pages, menu et composants en brouillon."
          >
            <Sparkles className="size-3.5" aria-hidden /> Générer le site
          </button>
          <button
            type="button"
            disabled={thinking}
            onClick={() => void send("audit")}
            className="inline-flex items-center gap-1 rounded border border-line px-2 py-1 text-xs font-medium"
            title="Audit de la page par les dix lois de l'UX, corrections proposées"
          >
            <Gauge className="size-3.5" aria-hidden /> Audit UX
          </button>
        </div>
        <form
          className="flex gap-2 p-2"
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          <label className="sr-only" htmlFor="ai-text">
            Votre demande
          </label>
          <textarea
            id="ai-text"
            rows={2}
            className="min-h-0 flex-1 resize-none rounded border border-line px-2 py-1 text-sm"
            placeholder={selected ? `Que faire du bloc ${selected} ?` : "Ex. : ajoute une section témoignages"}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void send();
              }
            }}
          />
          <button type="submit" disabled={thinking || !text.trim()} className="rounded bg-primary px-3 text-white" aria-label="Envoyer">
            {thinking ? <Loader2 className="size-4 animate-spin" /> : <Send className="size-4" />}
          </button>
          <button
            type="button"
            className="rounded border border-line px-2"
            aria-label="Nouvelle conversation"
            onClick={() => {
              localStorage.removeItem(key);
              setConv(null);
              setSteps([]);
            }}
          >
            <Plus className="size-4" />
          </button>
        </form>
      </aside>
    </div>
  );
}
