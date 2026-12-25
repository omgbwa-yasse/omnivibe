"use client";

import { useEffect, useRef, useState } from "react";

type Entry = { command: string; status: string; output: string; pendingId?: number; decided?: string };
type Lang = "fr" | "en";

const TEXT = {
  fr: {
    placeholder: "Commande… (help, ls chat/messages -n 5, count tasks/tasks status=open)",
    run: "Exécuter",
    confirm: "Confirmer",
    refuse: "Refuser",
    preview: "Aperçu : rien n'est enregistré tant que vous ne confirmez pas.",
    tokens: "Jeton MCP",
    tokenName: "Nom du client (ex. Claude Desktop)",
    write: "Écriture autorisée",
    create: "Créer le jeton",
    once: "Copiez ce jeton maintenant : il ne sera plus affiché.",
    error: "Erreur réseau",
  },
  en: {
    placeholder: "Command… (help, ls chat/messages -n 5, count tasks/tasks status=open)",
    run: "Run",
    confirm: "Confirm",
    refuse: "Refuse",
    preview: "Preview: nothing is saved until you confirm.",
    tokens: "MCP token",
    tokenName: "Client name (e.g. Claude Desktop)",
    write: "Allow writes",
    create: "Create token",
    once: "Copy this token now: it will not be shown again.",
    error: "Network error",
  },
};

async function call(path: string, body?: unknown) {
  const res = await fetch(`/ai-shell/api/${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { ok: res.ok, data: await res.json().catch(() => ({})) };
}

export function ShellApp({ entityId, lang }: { entityId: number; lang: Lang }) {
  const t = TEXT[lang];
  const [entries, setEntries] = useState<Entry[]>([]);
  const [line, setLine] = useState("");
  const [busy, setBusy] = useState(false);
  const [history, setHistory] = useState<string[]>([]);
  const [cursor, setCursor] = useState(-1);
  const [words, setWords] = useState<string[]>([]);
  const [tokenName, setTokenName] = useState("");
  const [tokenWrite, setTokenWrite] = useState(false);
  const [newToken, setNewToken] = useState("");
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    void call(`complete?entity=${entityId}`).then(({ ok, data }) => {
      if (ok) setWords(data.items ?? []);
    });
  }, [entityId]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [entries]);

  async function run(command: string) {
    if (!command.trim() || busy) return;
    setBusy(true);
    setHistory((h) => [command, ...h.filter((x) => x !== command)].slice(0, 50));
    setCursor(-1);
    setLine("");
    const { data } = await call("run", { entity_id: entityId, command }).catch(() => ({ data: null }));
    setEntries((e) => [
      ...e,
      data
        ? {
            command,
            status: data.status ?? "error",
            output: data.output ?? data.message ?? "",
            pendingId: data.pending_id,
          }
        : { command, status: "error", output: t.error },
    ]);
    setBusy(false);
  }

  async function decide(index: number, confirm: boolean) {
    const entry = entries[index];
    if (!entry.pendingId) return;
    const { data } = await call(`pending/${entry.pendingId}/decide`, { entity_id: entityId, confirm });
    setEntries((e) => {
      const next = [...e];
      next[index] = { ...entry, decided: confirm ? "confirmed" : "refused" };
      return [
        ...next,
        {
          command: `${confirm ? "confirm" : "refuse"} #${entry.pendingId}`,
          status: data.status ?? "error",
          output: data.output ?? data.message ?? "",
        },
      ];
    });
  }

  function onKey(ev: React.KeyboardEvent<HTMLInputElement>) {
    if (ev.key === "Enter") run(line);
    else if (ev.key === "ArrowUp" && history.length) {
      ev.preventDefault();
      const c = Math.min(cursor + 1, history.length - 1);
      setCursor(c);
      setLine(history[c]);
    } else if (ev.key === "ArrowDown") {
      ev.preventDefault();
      const c = cursor - 1;
      setCursor(c);
      setLine(c >= 0 ? history[c] : "");
    } else if (ev.key === "Tab") {
      ev.preventDefault();
      const parts = line.split(" ");
      const last = parts.pop() ?? "";
      const match = words.filter((w) => w.startsWith(last));
      if (match.length === 1) setLine([...parts, match[0]].join(" ") + " ");
      else if (match.length > 1) setEntries((e) => [...e, { command: line, status: "ok", output: match.join("  ") }]);
    }
  }

  async function createToken() {
    const { ok, data } = await call("new-token", {
      entity_id: entityId,
      name: tokenName,
      scope: tokenWrite ? "write" : "read",
    });
    setNewToken(ok ? data.token : (data.message ?? t.error));
  }

  return (
    <div className="grid gap-4 p-4 lg:grid-cols-[1fr_18rem]">
      <section className="flex min-h-[70vh] flex-col rounded-lg bg-slate-950 font-mono text-sm text-slate-100">
        <div className="flex-1 space-y-3 overflow-auto p-4">
          {entries.map((entry, i) => (
            <div key={i}>
              <div className="text-emerald-400">$ {entry.command}</div>
              <pre className={`whitespace-pre-wrap ${entry.status === "error" ? "text-rose-300" : ""}`}>
                {entry.output}
              </pre>
              {entry.status === "preview" && entry.pendingId && !entry.decided && (
                <div className="mt-1 flex items-center gap-2">
                  <span className="text-amber-300">{t.preview}</span>
                  <button className="rounded bg-emerald-600 px-2 py-0.5" onClick={() => decide(i, true)}>
                    {t.confirm}
                  </button>
                  <button className="rounded bg-slate-700 px-2 py-0.5" onClick={() => decide(i, false)}>
                    {t.refuse}
                  </button>
                </div>
              )}
            </div>
          ))}
          <div ref={end} />
        </div>
        <div className="flex border-t border-slate-800">
          <span className="px-3 py-2 text-emerald-400">$</span>
          <input
            className="flex-1 bg-transparent py-2 outline-none"
            value={line}
            autoFocus
            spellCheck={false}
            placeholder={t.placeholder}
            onChange={(e) => setLine(e.target.value)}
            onKeyDown={onKey}
            aria-label={t.placeholder}
          />
          <button className="px-4 text-emerald-400 disabled:opacity-50" disabled={busy} onClick={() => run(line)}>
            {t.run}
          </button>
        </div>
      </section>
      <aside className="space-y-3 rounded-lg border p-4 text-sm">
        <h2 className="font-semibold">{t.tokens}</h2>
        <input
          className="w-full rounded border px-2 py-1"
          placeholder={t.tokenName}
          value={tokenName}
          onChange={(e) => setTokenName(e.target.value)}
        />
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={tokenWrite} onChange={(e) => setTokenWrite(e.target.checked)} />
          {t.write}
        </label>
        <button
          className="rounded bg-slate-900 px-3 py-1 text-white"
          onClick={createToken}
          disabled={!tokenName.trim()}
        >
          {t.create}
        </button>
        {newToken && (
          <div className="space-y-1">
            <p className="text-amber-700">{t.once}</p>
            <code className="block break-all rounded bg-slate-100 p-2">{newToken}</code>
          </div>
        )}
      </aside>
    </div>
  );
}
