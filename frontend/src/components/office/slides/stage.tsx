"use client";

import Collaboration from "@tiptap/extension-collaboration";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import { useEffect, useMemo, useRef, useState } from "react";

import type { Awareness } from "y-protocols/awareness";

import { SCHEMA } from "../rich-schema";
import {
  bodyOf,
  docText,
  H,
  hasText,
  ink,
  themeOf,
  W,
  type Box,
  type Deck,
  type ElJson,
  type SlideJson,
  type Theme,
} from "./model";
import { boxStyle, ElementView, ShapeView, SlideNumber } from "./view";
import type { SlideWords } from "./words";

const BRAND = "#1d4ed8";
const GRID = 20;
const HANDLES = ["nw", "n", "ne", "e", "se", "s", "sw", "w"] as const;
type Handle = (typeof HANDLES)[number];
type Guide = { axis: "x" | "y"; at: number };

// No empty line added after a last list: the first click in a box goes on with its bullets.
const BOX_SCHEMA = SCHEMA.map((x) => (x.name === "starterKit" ? x.configure({ trailingNode: false }) : x));

/** Text of one box, written by several people at the same time. */
function BoxEditor({
  deck,
  slide,
  e,
  theme,
  onEditor,
}: {
  deck: Deck;
  slide: string;
  e: ElJson;
  theme: Theme;
  onEditor: (x: Editor | null) => void;
}) {
  const [fragment] = useState(() => {
    const el = deck.element(slide, e.id);
    return el ? bodyOf(el) : undefined;
  });
  const extensions = useMemo(
    () => [...BOX_SCHEMA, ...(fragment ? [Collaboration.configure({ fragment })] : [])],
    [fragment],
  );
  const editor = useEditor({ extensions, immediatelyRender: false, autofocus: "end" }, [extensions]);
  useEffect(() => {
    onEditor(editor);
    return () => onEditor(null);
  }, [editor, onEditor]);
  return (
    <div
      className="absolute"
      style={{
        left: e.x,
        top: e.y,
        width: e.w,
        minHeight: e.h,
        height: e.h,
        transform: e.rot ? `rotate(${e.rot}deg)` : undefined,
      }}
    >
      {(e.type === "shape" || e.fill || e.stroke) && (
        <div
          className="absolute inset-0"
          style={{
            transform: [e.flipX && "scaleX(-1)", e.flipY && "scaleY(-1)"].filter(Boolean).join(" ") || undefined,
            opacity: e.alpha === undefined ? undefined : e.alpha / 100,
          }}
        >
          <ShapeView e={e} theme={theme} />
        </div>
      )}
      <div
        className={`office-text office-box cursor-text ${e.type === "shape" ? "office-box-shape" : ""}`}
        style={boxStyle(e, theme)}
      >
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}

export function Stage({
  deck,
  slide,
  theme: code,
  scale,
  canEdit,
  picked,
  editing,
  locale,
  w,
  awareness,
  onPick,
  onEdit,
  onEditor,
  onKey,
  onOpenChart,
  onPaint,
  painting,
  snapping,
  grid,
  gridSnap,
  number,
}: {
  deck: Deck;
  slide: SlideJson;
  theme: string;
  scale: number;
  canEdit: boolean;
  picked: string[];
  editing: string | null;
  locale: string;
  w: SlideWords;
  awareness: Awareness;
  onPick: (ids: string[]) => void;
  onEdit: (id: string | null) => void;
  onEditor: (e: Editor | null) => void;
  onKey: (e: React.KeyboardEvent) => void;
  onOpenChart: (id: string) => void;
  /** Copied formatting to give to the next element clicked. */
  onPaint: (id: string) => void;
  painting: boolean;
  snapping: boolean;
  grid: boolean;
  gridSnap: boolean;
  number?: number;
}) {
  const theme = themeOf(code);
  const [moving, setMoving] = useState<Record<string, Box>>({});
  const [guides, setGuides] = useState<Guide[]>([]);
  const [lasso, setLasso] = useState<Box | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const [turn, setTurn] = useState<{ id: string; rot: number } | null>(null);
  const shown = slide.elements.map((e) => ({
    ...e,
    ...moving[e.id],
    ...(turn?.id === e.id ? { rot: turn.rot } : {}),
  }));

  const [peers, setPeers] = useState<{ id: string; name: string; color: string }[]>([]);
  useEffect(() => {
    const read = () =>
      setPeers(
        [...awareness.getStates()].flatMap(([client, s]) => {
          const at = s.slide as { s: string; e?: string } | undefined;
          const user = s.user as { name?: string; color?: string } | undefined;
          return client === awareness.clientID || at?.s !== slide.id || !at.e
            ? []
            : [
                {
                  id: at.e,
                  name: user?.name ?? "",
                  color: /^#[0-9a-f]{6}$/i.test(user?.color ?? "") ? user!.color! : "#5b6678",
                },
              ];
        }),
      );
    awareness.on("change", read);
    read();
    return () => awareness.off("change", read);
  }, [awareness, slide.id]);

  function follow(e: React.PointerEvent, move: (dx: number, dy: number, m: PointerEvent) => void, end: () => void) {
    const [x0, y0] = [e.clientX, e.clientY];
    const go = (m: PointerEvent) => move((m.clientX - x0) / scale, (m.clientY - y0) / scale, m);
    const stop = () => {
      window.removeEventListener("pointermove", go);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
      setGuides([]);
      end();
    };
    window.addEventListener("pointermove", go);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
  }
  /** Lines a box can align with: the slide and the other elements. */
  function snap(box: Box, others: ElJson[]): { dx: number; dy: number; guides: Guide[] } {
    const out = { dx: 0, dy: 0, guides: [] as Guide[] };
    if (gridSnap) {
      const to = (v: number) => Math.round(v / GRID) * GRID - v;
      return { ...out, dx: to(box.x), dy: to(box.y) };
    }
    if (!snapping) return out;
    const tol = 6 / scale;
    for (const [axis, size, full] of [
      ["x", "w", W],
      ["y", "h", H],
    ] as const) {
      const lines = [0, full / 2, full, ...others.flatMap((o) => [o[axis], o[axis] + o[size] / 2, o[axis] + o[size]])];
      let best = tol;
      for (const part of [0, 0.5, 1])
        for (const l of lines) {
          const d = l - (box[axis] + box[size] * part);
          if (Math.abs(d) < Math.abs(best)) {
            best = d;
            out[axis === "x" ? "dx" : "dy"] = d;
            out.guides = [...out.guides.filter((g) => g.axis !== axis), { axis, at: l }];
          }
        }
    }
    return out;
  }

  function down(e: React.PointerEvent, el: ElJson) {
    if (!canEdit || e.button !== 0) return;
    e.stopPropagation();
    root.current?.focus({ preventScroll: true });
    if (painting) return onPaint(el.id);
    const block = el.grp ? slide.elements.filter((x) => x.grp === el.grp).map((x) => x.id) : [el.id];
    const was = picked.includes(el.id);
    if (e.shiftKey || e.ctrlKey || e.metaKey)
      return onPick(was ? picked.filter((x) => !block.includes(x)) : [...picked, ...block]);
    const ids = was ? picked : block;
    if (!was) onPick(ids);
    const group = slide.elements.filter((x) => ids.includes(x.id));
    const [x1, y1] = [Math.min(...group.map((g) => g.x)), Math.min(...group.map((g) => g.y))];
    const outer = {
      x: x1,
      y: y1,
      w: Math.max(...group.map((g) => g.x + g.w)) - x1,
      h: Math.max(...group.map((g) => g.y + g.h)) - y1,
    };
    let next: Record<string, Box> | null = null;
    follow(
      e,
      (dx, dy, m) => {
        if (!next && Math.hypot(dx, dy) * scale < 4) return;
        const s = m.altKey
          ? { dx: 0, dy: 0, guides: [] }
          : snap(
              { ...outer, x: outer.x + dx, y: outer.y + dy },
              slide.elements.filter((x) => !ids.includes(x.id)),
            );
        next = Object.fromEntries(
          group.map((g) => [g.id, { x: Math.round(g.x + dx + s.dx), y: Math.round(g.y + dy + s.dy), w: g.w, h: g.h }]),
        );
        setMoving(next);
        setGuides(s.guides);
      },
      () => {
        setMoving({});
        const moved = next;
        if (moved) deck.set(slide.id, ids, (x) => moved[x.id]);
        else if (was && picked.length === 1 && hasText(el.type)) onEdit(el.id);
      },
    );
  }
  function resize(e: React.PointerEvent, el: ElJson, h: Handle) {
    e.stopPropagation();
    e.preventDefault();
    let next: Box | null = null;
    follow(
      e,
      (dx, dy, m) => {
        let { x, y, w: bw, h: bh } = el;
        if (h.includes("e")) bw += dx;
        if (h.includes("w")) bw -= dx;
        if (h.includes("s")) bh += dy;
        if (h.includes("n")) bh -= dy;
        bw = Math.max(16, bw);
        bh = Math.max(el.shape === "line" ? 4 : 16, bh);
        // Pictures keep their proportions from a corner; Shift does the same for the rest.
        if (h.length === 2 && (el.type === "image") !== m.shiftKey) {
          const k = Math.max(bw / el.w, bh / el.h);
          [bw, bh] = [el.w * k, el.h * k];
        }
        if (h.includes("w")) x = el.x + el.w - bw;
        if (h.includes("n")) y = el.y + el.h - bh;
        next = { x: Math.round(x), y: Math.round(y), w: Math.round(bw), h: Math.round(bh) };
        setMoving({ [el.id]: next });
      },
      () => {
        setMoving({});
        if (next) deck.set(slide.id, [el.id], next);
      },
    );
  }

  /** Turns around the centre; stops every 15° unless Alt is held. */
  function rotate(e: React.PointerEvent, el: ElJson) {
    e.stopPropagation();
    e.preventDefault();
    const b = root.current!.getBoundingClientRect();
    const [cx, cy] = [b.left + (el.x + el.w / 2) * scale, b.top + (el.y + el.h / 2) * scale];
    let rot = el.rot ?? 0;
    follow(
      e,
      (_dx, _dy, m) => {
        const a = (Math.atan2(m.clientY - cy, m.clientX - cx) * 180) / Math.PI + 90;
        rot = m.altKey ? Math.round(a) : Math.round(a / 15) * 15;
        rot = ((rot % 360) + 360) % 360;
        setTurn({ id: el.id, rot });
      },
      () => {
        setTurn(null);
        deck.set(slide.id, [el.id], { rot: rot || undefined });
      },
    );
  }

  const single = picked.length === 1 ? shown.find((e) => e.id === picked[0]) : undefined;
  return (
    <div
      ref={root}
      tabIndex={0}
      role="group"
      aria-label={w.stage}
      onKeyDown={onKey}
      className="relative shadow-md outline-none focus-visible:outline-none"
      style={{ width: W * scale, height: H * scale }}
      onPointerDown={(e) => {
        if (e.button !== 0) return;
        // A click inside the box being written belongs to its editor.
        if ((e.target as HTMLElement).closest(".ProseMirror")) return;
        onEdit(null);
        if (!canEdit) return;
        onPick([]);
        const b = root.current!.getBoundingClientRect();
        const [px, py] = [(e.clientX - b.left) / scale, (e.clientY - b.top) / scale];
        let area: Box | null = null;
        follow(
          e,
          (dx, dy) => {
            area = { x: Math.min(px, px + dx), y: Math.min(py, py + dy), w: Math.abs(dx), h: Math.abs(dy) };
            setLasso(area);
          },
          () => {
            setLasso(null);
            const a = area;
            if (!a || a.w + a.h <= 10) return;
            const inside = slide.elements.filter(
              (x) => x.x < a.x + a.w && x.x + x.w > a.x && x.y < a.y + a.h && x.y + x.h > a.y,
            );
            const groups = new Set(inside.map((x) => x.grp).filter(Boolean));
            onPick(slide.elements.filter((x) => inside.includes(x) || groups.has(x.grp)).map((x) => x.id));
          },
        );
      }}
    >
      <div
        className="office-slide"
        style={{
          width: W,
          height: H,
          background: ink(slide.bg ?? "back", theme),
          transform: `scale(${scale})`,
          transformOrigin: "0 0",
        }}
      >
        {shown.map((e) =>
          e.id === editing && canEdit ? (
            <BoxEditor key={`edit-${e.id}`} deck={deck} slide={slide.id} e={e} theme={theme} onEditor={onEditor} />
          ) : (
            <div
              key={e.id}
              data-el={e.id}
              onPointerDown={(p) => down(p, e)}
              onDoubleClick={() => {
                if (!canEdit) return;
                if (hasText(e.type)) onEdit(e.id);
                else if (e.type === "chart") onOpenChart(e.id);
              }}
              className={canEdit ? `${painting ? "cursor-copy" : "cursor-move"} touch-none` : ""}
            >
              <ElementView e={e} theme={theme} locale={locale} />
              {canEdit && e.role && !docText(e.doc).trim() && (
                <div className="pointer-events-none absolute" style={{ left: e.x, top: e.y, width: e.w, height: e.h }}>
                  <div
                    className="office-box rounded border border-dashed border-current opacity-45"
                    style={boxStyle(e, theme)}
                  >
                    <p>{e.role === "title" ? w.hintTitle : w.hintBody}</p>
                  </div>
                </div>
              )}
            </div>
          ),
        )}
        <SlideNumber n={number} theme={theme} />
        {grid && (
          <div
            className="pointer-events-none absolute inset-0"
            style={{
              backgroundImage:
                "linear-gradient(to right, rgb(120 130 150 / 0.35) 1px, transparent 1px), linear-gradient(to bottom, rgb(120 130 150 / 0.35) 1px, transparent 1px)",
              backgroundSize: `${GRID * 2}px ${GRID * 2}px`,
            }}
          />
        )}
      </div>
      <div className="pointer-events-none absolute inset-0">
        {shown
          .filter((e) => picked.includes(e.id) || e.id === editing)
          .map((e) => (
            <div
              key={e.id}
              className={`absolute border-2 ${e.id === editing ? "border-dashed" : ""}`}
              style={{
                left: e.x * scale - 1,
                top: e.y * scale - 1,
                width: e.w * scale + 2,
                height: e.h * scale + 2,
                borderColor: BRAND,
                transform: e.rot ? `rotate(${e.rot}deg)` : undefined,
              }}
            />
          ))}
        {peers.map((p) => {
          const e = shown.find((x) => x.id === p.id);
          return (
            e && (
              <div
                key={`${p.id}${p.name}`}
                className="absolute border-2"
                style={{
                  left: e.x * scale - 3,
                  top: e.y * scale - 3,
                  width: e.w * scale + 6,
                  height: e.h * scale + 6,
                  borderColor: p.color,
                }}
              >
                <span
                  className="absolute -top-5 start-0 rounded px-1 text-[11px] whitespace-nowrap text-white"
                  style={{ background: p.color }}
                >
                  {p.name}
                </span>
              </div>
            )
          );
        })}
        {guides.map((g) => (
          <i
            key={g.axis}
            className="absolute"
            style={
              g.axis === "x"
                ? { left: g.at * scale, top: 0, bottom: 0, width: 1, background: "#c2410c" }
                : { top: g.at * scale, left: 0, right: 0, height: 1, background: "#c2410c" }
            }
          />
        ))}
        {lasso && (
          <div
            className="absolute border"
            style={{
              left: lasso.x * scale,
              top: lasso.y * scale,
              width: lasso.w * scale,
              height: lasso.h * scale,
              borderColor: BRAND,
              background: `${BRAND}22`,
            }}
          />
        )}
        {canEdit && single && !editing && (
          <div
            className="absolute"
            style={{
              left: single.x * scale,
              top: single.y * scale,
              width: single.w * scale,
              height: single.h * scale,
              transform: single.rot ? `rotate(${single.rot}deg)` : undefined,
            }}
          >
            <span
              onPointerDown={(e) => rotate(e, single)}
              className="pointer-events-auto absolute -top-6 left-1/2 size-3 -translate-x-1/2 cursor-grab touch-none rounded-full border-2 pointer-coarse:size-5"
              style={{ borderColor: BRAND, background: BRAND }}
            />
            {turn && (
              <span className="absolute -top-12 left-1/2 -translate-x-1/2 rounded bg-gray-900 px-1 text-xs text-white">
                {turn.rot}°
              </span>
            )}
            {HANDLES.filter((h) => single.shape !== "line" || h === "e" || h === "w").map((h) => (
              <span
                key={h}
                onPointerDown={(e) => resize(e, single, h)}
                className="pointer-events-auto absolute size-2.5 touch-none rounded-full border-2 bg-white pointer-coarse:size-5"
                style={{
                  borderColor: BRAND,
                  cursor: `${h}-resize`,
                  transform: "translate(-50%, -50%)",
                  left: h.includes("w") ? 0 : h.includes("e") ? "100%" : "50%",
                  top: h.includes("n") ? 0 : h.includes("s") ? "100%" : "50%",
                }}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
