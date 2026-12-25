"use client";

import { useEffect, useId, useRef, useState } from "react";
import { AppWindow, Bot, UserRound } from "lucide-react";

import { LINKS } from "@/components/nav-links";
import { useT } from "@/i18n/client";
import { APPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";

type AppHit = { name: string; label: string; number: number | null };
type PersonHit = {
  id: number;
  username: string;
  name: string;
  position: string;
  entity: string;
  same_organisation: boolean;
};
type AgentHit = { handle: string; name: string };
type Hit = { kind: "app"; app: AppHit } | { kind: "person"; person: PersonHit } | { kind: "agent"; agent: AgentHit };

export type Signs = { app: string; person: string };
export const DEFAULT_SIGNS: Signs = { app: "@", person: "__" };

const esc = (v: string) => v.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

/** « @gar » → apps, « __mar » → people (symbols set by the entity, P13 / P14), typed just before the caret. */
export function tokenRegex(signs: Signs): RegExp {
  const longest = [signs.app, signs.person]
    .sort((a, b) => b.length - a.length)
    .map(esc)
    .join("|");
  return new RegExp(`(^|\\s)(${longest})([\\p{L}\\p{N}_.-]*)$`, "u");
}

const TEXT = {
  fr: {
    apps: "Applications",
    agents: "Mes agents",
    people: "Personnes",
    other: "Autres organisations",
    none: "Aucun résultat",
    hint: "@ application · __ personne",
  },
  en: {
    apps: "Apps",
    agents: "My agents",
    people: "People",
    other: "Other organisations",
    none: "No result",
    hint: "@ app · __ person",
  },
};

/**
 * Text box of the assistant: typing « @ » suggests the installed apps, « __ » the people (own organisation
 * first). Arrows move, Enter or Tab inserts « @garage » / « __login », Escape closes. Enter alone sends.
 */
export function MentionInput({
  value,
  onChange,
  onSubmit,
  entityId,
  lang,
  disabled,
  placeholder,
  signs = DEFAULT_SIGNS,
  bare = false,
}: {
  value: string;
  onChange: (v: string) => void;
  onSubmit: () => void;
  entityId: number;
  lang: "fr" | "en";
  disabled?: boolean;
  placeholder: string;
  signs?: Signs;
  /** Borderless text box, for a composer that draws its own frame (the hint then goes on the right). */
  bare?: boolean;
}) {
  const t = TEXT[lang];
  const id = useId();
  const box = useRef<HTMLTextAreaElement>(null);
  const [token, setToken] = useState<{ sign: "app" | "person"; q: string; start: number } | null>(null);
  const [hits, setHits] = useState<Hit[]>([]);
  const [active, setActive] = useState(0);
  const [apps, setApps] = useState<AppHit[] | null>(null);
  const [agents, setAgents] = useState<AgentHit[]>([]);
  const { t: tr } = useT();
  // The interface name of an app (« Tâches », not the manifest's « Tasks »).
  const nameOf = (a: AppHit) => {
    const cat = APPS.find((x) => x.module === a.name);
    if (cat) return lang === "en" ? cat.en : cat.fr;
    const link = MODULE_HREF[a.name] && LINKS.find((l) => l.href === MODULE_HREF[a.name]);
    return link ? tr(link.label) : a.label;
  };

  useEffect(() => {
    if (!token) return;
    let live = true;
    const norm = (v: string) =>
      v
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase();
    const timer = setTimeout(async () => {
      if (token.sign === "app") {
        // Installed apps, read once, then filtered here on their interface names.
        let list = apps;
        let agentList = agents;
        if (!list) {
          const res = await fetch(`/ai-dock/api/mentions?entity=${entityId}&kind=apps`);
          const data = res.ok ? await res.json() : {};
          list = (data.apps ?? []) as AppHit[];
          list = list.map((a) => ({ ...a, label: nameOf(a) }));
          agentList = (data.agents ?? []) as AgentHit[];
          if (live) {
            setApps(list);
            setAgents(agentList);
          }
        }
        const q = norm(token.q);
        const rank = (a: AppHit) => {
          const label = norm(a.label);
          if (!q || label.startsWith(q)) return 0;
          return label.split(/[\s/()-]+/).some((w) => w.startsWith(q)) || a.name.startsWith(q) ? 1 : 2;
        };
        const found = list
          .filter((a) => !q || norm(`${a.label} ${a.name}`).includes(q))
          .sort((x, y) => rank(x) - rank(y) || x.label.localeCompare(y.label));
        const mine = agentList.filter((a) => !q || norm(`${a.name} ${a.handle}`).includes(q));
        if (live) {
          setHits([
            ...mine.map((agent): Hit => ({ kind: "agent", agent })),
            ...found.slice(0, 20).map((app): Hit => ({ kind: "app", app })),
          ]);
          setActive(0);
        }
        return;
      }
      const res = await fetch(`/ai-dock/api/mentions?entity=${entityId}&kind=people&q=${encodeURIComponent(token.q)}`);
      const data = res.ok ? await res.json() : {};
      if (!live) return;
      setHits((data.people ?? []).map((person: PersonHit) => ({ kind: "person", person })));
      setActive(0);
    }, 120);
    return () => {
      live = false;
      clearTimeout(timer);
    };
    // nameOf only reads constants and the language
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, entityId, apps, agents]);

  const detect = (text: string, caret: number) => {
    const m = tokenRegex(signs).exec(text.slice(0, caret));
    // « @IA » (the AI of the chat) is not an app.
    if (!m || (m[2] === signs.app && /^(ia|ai)$/i.test(m[3]))) {
      setToken(null);
      setHits([]);
      return;
    }
    setToken({ sign: m[2] === signs.app ? "app" : "person", q: m[3], start: caret - m[3].length - m[2].length });
  };

  const pick = (hit: Hit) => {
    if (!token) return;
    const el = box.current;
    const caret = el?.selectionStart ?? value.length;
    const word =
      hit.kind === "app"
        ? `${signs.app}${hit.app.name} `
        : hit.kind === "agent"
          ? `@${hit.agent.handle} `
          : `${signs.person}${hit.person.username} `;
    const next = value.slice(0, token.start) + word + value.slice(caret);
    onChange(next);
    setToken(null);
    setHits([]);
    requestAnimationFrame(() => {
      const at = token.start + word.length;
      el?.focus();
      el?.setSelectionRange(at, at);
    });
  };

  const open = token !== null;
  const firstOther = hits.findIndex((h) => h.kind === "person" && !h.person.same_organisation);
  const firstApp = hits.findIndex((h) => h.kind === "app");
  const hasAgents = hits.some((h) => h.kind === "agent");

  return (
    <div className="relative flex-1">
      {open && (
        <ul
          id={`${id}-list`}
          role="listbox"
          aria-label={token.sign === "app" ? t.apps : t.people}
          className="absolute bottom-full z-10 mb-1 max-h-64 w-full overflow-y-auto rounded-md border border-line bg-surface p-1 text-sm shadow-lg"
        >
          <li role="presentation" className="px-2 py-1 text-xs font-semibold text-muted">
            {token.sign === "app" ? (hasAgents ? t.agents : t.apps) : t.people}
          </li>
          {hits.length === 0 && (
            <li role="presentation" className="px-2 py-1 text-muted">
              {t.none}
            </li>
          )}
          {hits.map((h, i) => (
            <li
              key={h.kind === "app" ? h.app.name : h.kind === "agent" ? `agent-${h.agent.handle}` : h.person.id}
              role="none"
            >
              {hasAgents && i === firstApp && (
                <p className="border-t border-line px-2 pt-1.5 pb-1 text-xs font-semibold text-muted">{t.apps}</p>
              )}
              {i === firstOther && (
                <p className="border-t border-line px-2 pt-1.5 pb-1 text-xs font-semibold text-muted">{t.other}</p>
              )}
              <button
                type="button"
                role="option"
                id={`${id}-o${i}`}
                aria-selected={i === active}
                tabIndex={-1}
                className={`flex w-full items-center gap-2 rounded px-2 py-1.5 text-start ${i === active ? "bg-brand-subtle" : "hover:bg-brand-subtle"}`}
                onMouseDown={(e) => {
                  e.preventDefault();
                  pick(h);
                }}
              >
                {h.kind === "agent" ? (
                  <>
                    <Bot className="size-4 shrink-0 text-brand" aria-hidden />
                    <span className="truncate">{h.agent.name}</span>
                    <span className="ms-auto text-xs text-muted">agent · @{h.agent.handle}</span>
                  </>
                ) : h.kind === "app" ? (
                  <>
                    <AppWindow className="size-4 shrink-0 text-brand" aria-hidden />
                    <span className="truncate">{h.app.label}</span>
                    <span className="ms-auto text-xs text-muted">
                      {signs.app}
                      {h.app.name}
                    </span>
                  </>
                ) : (
                  <>
                    <UserRound className="size-4 shrink-0 text-brand" aria-hidden />
                    <span className="min-w-0">
                      <span className="block truncate">{h.person.name}</span>
                      <span className="block truncate text-xs text-muted">
                        {h.person.position} · {h.person.entity}
                      </span>
                    </span>
                  </>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
      <textarea
        ref={box}
        className={
          bare
            ? "block min-h-[2.5rem] w-full resize-none border-0 bg-transparent px-3 pt-3 text-sm outline-none focus:ring-0"
            : "input min-h-[2.5rem] w-full resize-none text-sm"
        }
        rows={2}
        value={value}
        placeholder={placeholder}
        aria-label={placeholder}
        aria-describedby={`${id}-hint`}
        role="combobox"
        aria-expanded={open}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        aria-activedescendant={open && hits.length ? `${id}-o${active}` : undefined}
        disabled={disabled}
        onChange={(e) => {
          onChange(e.target.value);
          detect(e.target.value, e.target.selectionStart ?? e.target.value.length);
        }}
        onClick={(e) => detect(value, e.currentTarget.selectionStart ?? value.length)}
        onBlur={() => setToken(null)}
        onKeyDown={(e) => {
          if (open && hits.length) {
            if (e.key === "ArrowDown" || e.key === "ArrowUp") {
              e.preventDefault();
              setActive((a) => (a + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length);
              return;
            }
            if (e.key === "Enter" || e.key === "Tab") {
              e.preventDefault();
              pick(hits[active]);
              return;
            }
          }
          if (open && e.key === "Escape") {
            e.preventDefault();
            setToken(null);
            return;
          }
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            onSubmit();
          }
        }}
      />
      <p id={`${id}-hint`} className={bare ? "sr-only" : "mt-0.5 text-[11px] text-muted"}>
        {t.hint.replace("@", signs.app).replace("__", signs.person)}
      </p>
    </div>
  );
}
