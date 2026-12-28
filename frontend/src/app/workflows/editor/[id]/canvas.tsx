"use client";

import { Link2, Plus, Save, Trash2 } from "lucide-react";
import { useRef, useState, useTransition } from "react";

import { addStep, addTransition, loadGraph, removeStep, removeTransition, savePositions, type Graph } from "./actions";

const W = 160;
const H = 70;
const KINDS: Record<string, string> = { approval: "Validation", task: "Tâche", signature: "Signature", notice: "Information" };

/** Add-on workflows_visual_editor: boxes and arrows of a circuit, moved by drag and drop. */
export function Canvas({ initial }: { initial: Graph }) {
  const [g, setG] = useState(initial);
  const [pos, setPos] = useState(initial.positions);
  const [drag, setDrag] = useState<{ id: string; dx: number; dy: number } | null>(null);
  const [link, setLink] = useState<{ source: number; outcome: string } | null>(null);
  const [name, setName] = useState("");
  const [kind, setKind] = useState("approval");
  const [message, setMessage] = useState("");
  const [pending, start] = useTransition();
  const svg = useRef<SVGSVGElement>(null);
  const edit = g.editable;

  const reload = async (note = "") => {
    const fresh = await loadGraph(g.id);
    setG(fresh);
    setPos((cur) => ({ ...fresh.positions, ...Object.fromEntries(Object.entries(cur).filter(([k]) => k in fresh.positions)) }));
    setMessage(note);
  };
  const run = (fn: () => Promise<{ ok: boolean; message?: string }>, note: string) =>
    start(async () => {
      const r = await fn();
      await reload(r.ok ? note : (r.message ?? "Refusé"));
    });

  const point = (e: React.PointerEvent) => {
    const r = svg.current!.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };
  const center = (id: number | string) => {
    const p = pos[String(id)] ?? { x: 0, y: 0 };
    return { x: p.x + W / 2, y: p.y + H / 2 };
  };
  const width = Math.max(900, ...Object.values(pos).map((p) => p.x + W + 120));
  const height = Math.max(500, ...Object.values(pos).map((p) => p.y + H + 120));

  return (
    <div className="flex flex-col gap-3">
      {edit ? (
        <div className="flex flex-wrap items-end gap-2 text-sm">
          <label className="flex flex-col gap-1">
            Nouvelle étape
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Visa du chef de service" />
          </label>
          <label className="flex flex-col gap-1">
            Nature
            <select className="input" value={kind} onChange={(e) => setKind(e.target.value)}>
              {Object.entries(KINDS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="btn-secondary"
            disabled={!name.trim() || pending}
            onClick={() => {
              run(() => addStep(g.id, name.trim(), kind, g.steps.length + 1), "Étape ajoutée");
              setName("");
            }}
          >
            <Plus className="size-4" aria-hidden /> Ajouter
          </button>
          <button type="button" className="btn-primary" disabled={pending} onClick={() => start(async () => {
            const r = await savePositions(g.id, pos);
            setG(r);
            setMessage("Dessin enregistré (export BPMN mis à jour)");
          })}>
            <Save className="size-4" aria-hidden /> Enregistrer le dessin
          </button>
          <span className="text-muted" role="status">
            {link ? "Cliquez l'étape d'arrivée, ou « Fin » pour terminer le circuit" : message}
          </span>
        </div>
      ) : (
        <p className="text-sm text-muted">Circuit publié (version {g.version}) : lecture seule. Créez une nouvelle version pour le modifier.</p>
      )}
      <div className="overflow-auto rounded-lg border border-line bg-gray-50 dark:bg-gray-900">
        <svg
          ref={svg}
          width={width}
          height={height}
          role="img"
          aria-label={`Circuit ${g.name}`}
          onPointerMove={(e) => {
            if (!drag) return;
            const p = point(e);
            setPos((cur) => ({ ...cur, [drag.id]: { x: Math.max(0, p.x - drag.dx), y: Math.max(0, p.y - drag.dy) } }));
          }}
          onPointerUp={() => setDrag(null)}
        >
          <defs>
            <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor" />
            </marker>
          </defs>
          {g.transitions.map((t) => {
            const a = center(t.source);
            const b = t.target ? center(t.target) : { x: a.x + W, y: a.y + (t.outcome === "rejected" ? 60 : 0) };
            const color = t.outcome === "rejected" ? "#dc2626" : "#16a34a";
            const mx = (a.x + b.x) / 2;
            const my = (a.y + b.y) / 2 - 14;
            return (
              <g key={t.id} style={{ color }}>
                <path d={`M ${a.x + W / 2} ${a.y} C ${mx} ${a.y}, ${mx} ${b.y}, ${b.x - (t.target ? W / 2 : 0)} ${b.y}`} fill="none" stroke={color} strokeWidth={2} markerEnd="url(#arrow)" />
                {!t.target && <circle cx={b.x + 10} cy={b.y} r={9} fill="white" stroke={color} strokeWidth={3} />}
                <text x={mx} y={my} fontSize={11} fill={color} textAnchor="middle">
                  {t.name || (t.outcome === "rejected" ? "Rejet" : "Accord")}
                </text>
                {edit && (
                  <text x={mx} y={my + 16} fontSize={11} fill="#6b7280" textAnchor="middle" className="cursor-pointer" onClick={() => run(() => removeTransition(t.id), "Flèche retirée")}>
                    ✕
                  </text>
                )}
              </g>
            );
          })}
          {g.steps.map((s) => {
            const p = pos[String(s.id)] ?? { x: 0, y: 0 };
            return (
              <g
                key={s.id}
                transform={`translate(${p.x} ${p.y})`}
                className={edit ? "cursor-grab" : ""}
                onPointerDown={(e) => {
                  if (!edit) return;
                  if (link) {
                    if (link.source !== s.id) run(() => addTransition(g.id, link.source, s.id, link.outcome), "Flèche ajoutée");
                    setLink(null);
                    return;
                  }
                  const q = point(e);
                  setDrag({ id: String(s.id), dx: q.x - p.x, dy: q.y - p.y });
                }}
              >
                <rect width={W} height={H} rx={10} fill="white" stroke={link ? "#2563eb" : "#9ca3af"} strokeWidth={link ? 2 : 1} />
                <text x={10} y={22} fontSize={13} fontWeight={600}>
                  {s.name.length > 20 ? `${s.name.slice(0, 19)}…` : s.name}
                </text>
                <text x={10} y={40} fontSize={11} fill="#6b7280">
                  {KINDS[s.kind] ?? s.kind}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      {edit && (
        <ul className="grid gap-1 text-sm sm:grid-cols-2">
          {g.steps.map((s) => (
            <li key={s.id} className="flex flex-wrap items-center gap-1">
              <span className="min-w-32 font-medium">{s.name}</span>
              <button type="button" className="btn-secondary px-2 py-0.5 text-xs" onClick={() => setLink({ source: s.id, outcome: "approved" })}>
                <Link2 className="size-3" aria-hidden /> Accord →
              </button>
              <button type="button" className="btn-secondary px-2 py-0.5 text-xs" onClick={() => setLink({ source: s.id, outcome: "rejected" })}>
                <Link2 className="size-3" aria-hidden /> Rejet →
              </button>
              <button type="button" className="btn-secondary px-2 py-0.5 text-xs" onClick={() => run(() => addTransition(g.id, s.id, null, "approved"), "Fin ajoutée")}>
                Fin
              </button>
              <button type="button" className="btn-secondary px-2 py-0.5 text-xs" aria-label={`Retirer ${s.name}`} onClick={() => run(() => removeStep(s.id), "Étape retirée")}>
                <Trash2 className="size-3" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
