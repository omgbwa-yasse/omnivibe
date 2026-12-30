"use client";

import { ArrowDown, ArrowUp, Trash2, X } from "lucide-react";
import { useState } from "react";

import { Dialog } from "../dialog";
import { Tool } from "../toolbar";
import { animated, found, replaced } from "./arrange";
import {
  docText,
  EFFECTS,
  TRANSITIONS,
  type Deck,
  type DeckJson,
  type Effect,
  type ElData,
  type ElJson,
  type SlideJson,
  type Transition,
} from "./model";
import type { MoreWords } from "./more-words";
import { SHAPES } from "./shapes";
import { ScaledSlide } from "./view";
import type { SlideWords } from "./words";

export function Panel({
  title,
  close,
  onClose,
  children,
}: {
  title: string;
  close: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  return (
    <aside
      aria-label={title}
      className="flex w-72 shrink-0 flex-col border-s border-line bg-surface max-md:absolute max-md:inset-y-0 max-md:end-0 max-md:z-20 max-md:shadow-lg"
    >
      <div className="flex items-center border-b border-line px-3 py-2">
        <h2 className="me-auto text-sm font-semibold">{title}</h2>
        <Tool icon={X} label={close} onClick={onClose} />
      </div>
      <div className="grid min-h-0 flex-1 content-start gap-4 overflow-y-auto p-3 text-sm">{children}</div>
    </aside>
  );
}

function Part({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-2">
      <h3 className="font-medium">{title}</h3>
      {children}
    </section>
  );
}
/** Sent when the person leaves the field, so that typing « 120 » does not pass through 1 and 12. */
function Num({
  label,
  value,
  min,
  max,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="grid gap-0.5 text-xs text-muted">
      {label}
      <input
        key={value}
        type="number"
        className="input h-8 text-fg"
        min={min}
        max={max}
        defaultValue={value}
        onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
        onBlur={(e) => {
          const v = Math.round(Number(e.target.value));
          if (e.target.value !== "" && Number.isFinite(v) && v !== value) onChange(Math.max(min, Math.min(max, v)));
        }}
      />
    </label>
  );
}
function Range({
  label,
  value,
  min,
  max,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  onChange: (v: number) => void;
}) {
  return (
    <label className="grid gap-0.5 text-xs text-muted">
      <span className="flex justify-between">
        {label}
        <span className="tabular-nums">{value}</span>
      </span>
      <input type="range" min={min} max={max} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}
function Choice<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: [T, string][];
  onChange: (v: T) => void;
}) {
  return (
    <label className="grid gap-0.5 text-xs text-muted">
      {label}
      <select className="input h-8 text-fg" value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map(([v, t]) => (
          <option key={v} value={v}>
            {t}
          </option>
        ))}
      </select>
    </label>
  );
}

/** Exact place, outline, opacity, and corrections of a picture. */
export function FormatPanel({
  list,
  x,
  onSet,
  onClose,
}: {
  list: ElJson[];
  x: MoreWords;
  onSet: (patch: Partial<ElData>) => void;
  onClose: () => void;
}) {
  const e = list[0];
  const one = list.length === 1;
  const line = e?.shape === "line";
  function crop(side: number, percent: number) {
    const old = e.crop ?? [0, 0, 0, 0];
    const next = old.map((v, i) => (i === side ? percent / 100 : v));
    const [w1, h1] = [1 - old[0] - old[2], 1 - old[1] - old[3]];
    const [w2, h2] = [1 - next[0] - next[2], 1 - next[1] - next[3]];
    if (w2 < 0.05 || h2 < 0.05) return;
    // What remains keeps its size and its place on the slide.
    onSet({
      crop: next.some(Boolean) ? next : undefined,
      fit: undefined,
      x: Math.round(e.x + ((next[0] - old[0]) / w1) * e.w),
      y: Math.round(e.y + ((next[1] - old[1]) / h1) * e.h),
      w: Math.max(8, Math.round((e.w * w2) / w1)),
      h: Math.max(8, Math.round((e.h * h2) / h1)),
    });
  }
  return (
    <Panel title={x.options} close={x.close} onClose={onClose}>
      {!e && <p className="text-muted">{x.pickOne}</p>}
      {e && one && (
        <Part title={x.position}>
          <div className="grid grid-cols-2 gap-2">
            <Num label={x.x} value={e.x} min={-2000} max={4000} onChange={(v) => onSet({ x: v })} />
            <Num label={x.y} value={e.y} min={-2000} max={4000} onChange={(v) => onSet({ y: v })} />
            <Num label={x.width} value={e.w} min={4} max={4000} onChange={(v) => onSet({ w: v })} />
            {!line && <Num label={x.height} value={e.h} min={4} max={4000} onChange={(v) => onSet({ h: v })} />}
            <Num
              label={x.angle}
              value={e.rot ?? 0}
              min={-360}
              max={360}
              onChange={(v) => onSet({ rot: ((v % 360) + 360) % 360 || undefined })}
            />
          </div>
        </Part>
      )}
      {e && (
        <Part title={x.formatMenu}>
          <Range
            label={`${x.opacity} (%)`}
            value={e.alpha ?? 100}
            min={5}
            max={100}
            onChange={(v) => onSet({ alpha: v === 100 ? undefined : v })}
          />
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={!!e.shadow}
              onChange={(v) => onSet({ shadow: v.target.checked || undefined })}
            />
            {x.shadow}
          </label>
          <Range
            label={x.thickness}
            value={e.sw ?? (line ? Math.max(2, Math.min(e.h, 12)) : 3)}
            min={1}
            max={24}
            onChange={(v) => onSet({ sw: v })}
          />
          <Choice
            label={x.dash}
            value={e.dash ?? ""}
            options={[
              ["", x.solid],
              ["dash", x.dashed],
              ["dot", x.dotted],
            ]}
            onChange={(v) => onSet({ dash: v || undefined })}
          />
          {line && (
            <Choice
              label={x.heads}
              value={String(e.heads ?? "")}
              options={[
                ["", x.noHead],
                ["1", x.oneHead],
                ["2", x.twoHeads],
              ]}
              onChange={(v) => onSet({ heads: v ? (Number(v) as 1 | 2) : undefined })}
            />
          )}
        </Part>
      )}
      {e?.type === "image" && (
        <Part title={x.picture}>
          <Choice
            label={x.fit}
            value={e.fit ?? ""}
            options={[
              ["", x.contain],
              ["cover", x.cover],
            ]}
            onChange={(v) => onSet({ fit: v || undefined, crop: undefined })}
          />
          <Choice
            label={x.mask}
            value={e.mask ?? ""}
            options={[
              ["", x.maskNone],
              ["round", x.maskRound],
              ["ellipse", x.maskEllipse],
            ]}
            onChange={(v) => onSet({ mask: v || undefined })}
          />
          <p className="text-xs font-medium">{x.crop}</p>
          <div className="grid grid-cols-2 gap-2">
            {[x.cropLeft, x.cropTop, x.cropRight, x.cropBottom].map((label, i) => (
              <Num
                key={label}
                label={label}
                value={Math.round((e.crop?.[i] ?? 0) * 100)}
                min={0}
                max={90}
                onChange={(v) => crop(i, v)}
              />
            ))}
          </div>
          <Range
            label={x.bright}
            value={e.bright ?? 0}
            min={-80}
            max={80}
            onChange={(v) => onSet({ bright: v || undefined })}
          />
          <Range
            label={x.contrast}
            value={e.contrast ?? 0}
            min={-80}
            max={80}
            onChange={(v) => onSet({ contrast: v || undefined })}
          />
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={!!e.gray}
              onChange={(v) => onSet({ gray: v.target.checked || undefined })}
            />
            {x.gray}
          </label>
          <button
            type="button"
            className="btn-secondary"
            onClick={() =>
              onSet({
                crop: undefined,
                fit: undefined,
                mask: undefined,
                bright: undefined,
                contrast: undefined,
                gray: undefined,
                alpha: undefined,
              })
            }
          >
            {x.reset}
          </button>
        </Part>
      )}
      {e && one && (
        <label className="grid gap-1 text-xs text-muted">
          {x.alt}
          <input
            key={e.id}
            className="input h-8 text-fg"
            defaultValue={e.alt}
            maxLength={200}
            onBlur={(v) => v.target.value !== (e.alt ?? "") && onSet({ alt: v.target.value || undefined })}
          />
        </label>
      )}
    </Panel>
  );
}

/** Transition of the slide, then the order in which its elements arrive. */
export function MotionPanel({
  deck,
  slide,
  state,
  picked,
  locale,
  x,
  onPick,
  onPreview,
  onClose,
}: {
  deck: Deck;
  slide: SlideJson;
  state: DeckJson;
  picked: string[];
  locale: string;
  x: MoreWords;
  onPick: (ids: string[]) => void;
  onPreview: () => void;
  onClose: () => void;
}) {
  const list = animated(slide);
  const free = picked.filter((id) => !list.some((e) => e.id === id));
  const name = (e: ElJson) =>
    docText(e.doc).trim().slice(0, 40) ||
    e.alt ||
    (e.type === "shape" ? SHAPES[e.shape ?? "rect"][locale === "en" ? 1 : 0] : `${x.element} ${e.z + 1}`);
  const move = (i: number, by: number) => {
    const next = [...list];
    [next[i], next[i + by]] = [next[i + by], next[i]];
    deck.change(() => next.forEach((e, k) => deck.set(slide.id, [e.id], { animAt: k })));
  };
  const effects = EFFECTS.map((e): [Effect, string] => [e, x[e]]);
  return (
    <Panel title={x.motion} close={x.close} onClose={onClose}>
      <Part title={x.transition}>
        <Choice
          label={x.effect}
          value={slide.trans ?? ""}
          options={[["", "—"], ...TRANSITIONS.map((t): [Transition, string] => [t, x[t]])]}
          onChange={(v) => deck.setSlide(slide.id, { trans: v || null })}
        />
        <button
          type="button"
          className="btn-secondary"
          onClick={() =>
            deck.change(() => state.slides.forEach((s) => deck.setSlide(s.id, { trans: slide.trans ?? null })))
          }
        >
          {x.transAll}
        </button>
      </Part>
      <Part title={x.animations}>
        <ol className="grid gap-2">
          {list.map((e, i) => (
            <li
              key={e.id}
              className={`grid gap-1.5 rounded-md border p-2 ${picked.includes(e.id) ? "border-brand" : "border-line"}`}
            >
              <div className="flex items-center gap-0.5">
                <button
                  type="button"
                  className="me-auto min-w-0 truncate text-start font-medium hover:text-brand"
                  onClick={() => onPick([e.id])}
                >
                  {i + 1}. {name(e)}
                </button>
                <Tool icon={ArrowUp} label={x.earlier} disabled={!i} onClick={() => move(i, -1)} />
                <Tool icon={ArrowDown} label={x.later} disabled={i === list.length - 1} onClick={() => move(i, 1)} />
                <Tool
                  icon={Trash2}
                  label={x.maskNone}
                  onClick={() => deck.set(slide.id, [e.id], { anim: undefined, animOn: undefined, animAt: undefined })}
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Choice
                  label={x.effect}
                  value={e.anim!}
                  options={effects}
                  onChange={(v) => deck.set(slide.id, [e.id], { anim: v })}
                />
                <Choice
                  label={x.start}
                  value={e.animOn ?? ""}
                  options={[
                    ["", x.onClick],
                    ["with", x.withPrevious],
                    ["after", x.afterPrevious],
                  ]}
                  onChange={(v) => deck.set(slide.id, [e.id], { animOn: v || undefined })}
                />
              </div>
            </li>
          ))}
        </ol>
        {!list.length && !free.length && <p className="text-muted">{x.animNone}</p>}
        <button
          type="button"
          className="btn-secondary"
          disabled={!free.length}
          onClick={() =>
            deck.change(() =>
              free.forEach((id, k) => deck.set(slide.id, [id], { anim: "fade", animAt: list.length + k })),
            )
          }
        >
          {x.animAdd}
        </button>
        <button type="button" className="btn-secondary" onClick={onPreview}>
          {x.preview}
        </button>
      </Part>
    </Panel>
  );
}

export function FindDialog({
  deck,
  state,
  canEdit,
  w,
  x,
  onOpen,
  onClose,
}: {
  deck: Deck;
  state: DeckJson;
  canEdit: boolean;
  w: SlideWords;
  x: MoreWords;
  onOpen: (id: string) => void;
  onClose: () => void;
}) {
  const [find, setFind] = useState("");
  const [by, setBy] = useState("");
  const hits = state.slides.map((s, i) => ({ s, i, n: found(s, find) })).filter((h) => h.n);
  const all = () =>
    deck.change(() =>
      hits.forEach(({ s }) =>
        s.elements.forEach((e) => {
          const r = e.doc && replaced(e.doc, find, by);
          if (r?.count) deck.setText(s.id, e.id, r.doc);
        }),
      ),
    );
  return (
    <Dialog title={x.find} closeLabel={x.close} onClose={onClose}>
      <div className="grid gap-3">
        <label className="grid gap-1 text-sm">
          {x.findText}
          <input className="input" autoFocus value={find} onChange={(e) => setFind(e.target.value)} />
        </label>
        {canEdit && (
          <div className="flex items-end gap-2">
            <label className="grid flex-1 gap-1 text-sm">
              {x.replaceText}
              <input className="input" value={by} onChange={(e) => setBy(e.target.value)} />
            </label>
            <button type="button" className="btn-primary" disabled={!hits.length} onClick={all}>
              {x.replaceAll}
            </button>
          </div>
        )}
        <p className="text-sm text-muted" aria-live="polite">
          {find && (hits.length ? `${x.results} : ${hits.length}` : x.noResult)}
        </p>
        <div className="flex flex-wrap gap-1">
          {hits.map(({ s, i, n }) => (
            <button
              key={s.id}
              type="button"
              className="rounded-md border border-line px-2 py-1 text-sm hover:border-brand"
              onClick={() => (onOpen(s.id), onClose())}
            >
              {w.slide} {i + 1} ({n})
            </button>
          ))}
        </div>
      </div>
    </Dialog>
  );
}

/** Every slide at once, to look over the whole and change the order. */
export function SlideGrid({
  deck,
  state,
  current,
  canEdit,
  locale,
  w,
  x,
  onOpen,
}: {
  deck: Deck;
  state: DeckJson;
  current: string;
  canEdit: boolean;
  locale: string;
  w: SlideWords;
  x: MoreWords;
  onOpen: (id: string) => void;
}) {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto bg-gray-100 p-4 dark:bg-gray-950">
      <p className="mb-3 text-sm text-muted">{x.gridHint}</p>
      <div className="flex flex-wrap gap-4">
        {state.slides.map((s, i) => (
          <button
            key={s.id}
            type="button"
            draggable={canEdit}
            aria-label={`${w.slide} ${i + 1}`}
            onDragStart={(e) => e.dataTransfer.setData("text/omni-slide", s.id)}
            onDragOver={(e) => e.dataTransfer.types.includes("text/omni-slide") && e.preventDefault()}
            onDrop={(e) => {
              const id = e.dataTransfer.getData("text/omni-slide");
              if (id) deck.move(id, i);
            }}
            onClick={() => onOpen(s.id)}
            className="grid gap-1 text-start"
          >
            <span
              className={`block overflow-hidden rounded border ${s.id === current ? "border-brand ring-2 ring-brand" : "border-line"} ${s.skip ? "opacity-50" : ""}`}
            >
              <ScaledSlide width={240} slide={s} theme={state.theme} locale={locale} />
            </span>
            <span className="text-xs text-muted">
              {i + 1}
              {s.skip ? ` · ${x.skipped}` : ""}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
