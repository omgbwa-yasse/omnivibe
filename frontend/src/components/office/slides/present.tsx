"use client";

import { ChevronLeft, ChevronRight, Eraser, Moon, PenLine, Target, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { steps } from "./arrange";
import { H, W, type DeckJson } from "./model";
import { moreWords } from "./more-words";
import { Presenter } from "./presenter";
import { SlideView } from "./view";
import type { SlideWords } from "./words";

export type Show = {
  /** Identifier of the first slide shown. */
  from: string;
  /** Seconds per slide, in a loop. */
  every?: number;
  presenter?: Window | null;
};

/** Full-screen show: arrows, space, click or swipe; Escape leaves. */
export function Present({
  deck: all,
  show,
  locale,
  w,
  onClose,
}: {
  deck: DeckJson;
  show: Show;
  locale: string;
  w: SlideWords;
  onClose: (id: string) => void;
}) {
  const x = moreWords(locale);
  const deck = useMemo(() => {
    const slides = all.slides.filter((s) => !s.skip || s.id === show.from);
    return { ...all, slides: slides.length ? slides : all.slides };
  }, [all, show.from]);
  const [place, setPlace] = useState(() => ({
    at: Math.max(
      0,
      deck.slides.findIndex((s) => s.id === show.from),
    ),
    now: 0,
  }));
  const [size, setSize] = useState({ w: 1280, h: 720 });
  const [mode, setMode] = useState<"" | "laser" | "pen">("");
  const [black, setBlack] = useState(false);
  const [spot, setSpot] = useState<{ x: number; y: number } | null>(null);
  const [ink, setInk] = useState<Record<string, string[]>>({});
  const box = useRef<HTMLDivElement>(null);
  const swipe = useRef(0);
  const typed = useRef("");
  const last = deck.slides.length - 1;
  const at = Math.min(place.at, last);
  const slide = deck.slides[at];
  const loop = !!show.every;

  const go = useCallback(
    (by: 1 | -1) =>
      setPlace((p) => {
        const i = Math.min(p.at, last);
        const plan = steps(deck.slides[i]);
        if (by > 0) {
          if (p.now < plan.last) return { at: i, now: p.now + 1 };
          if (i < last) return { at: i + 1, now: 0 };
          return loop ? { at: 0, now: 0 } : p;
        }
        if (p.now > 0) return { at: i, now: p.now - 1 };
        return i > 0 ? { at: i - 1, now: steps(deck.slides[i - 1]).last } : p;
      }),
    [deck, last, loop],
  );
  const key = useCallback(
    (k: string): boolean => {
      if (/^\d$/.test(k)) typed.current = (typed.current + k).slice(-3);
      else if (k === "Enter" && typed.current) {
        setPlace({ at: Math.max(0, Math.min(last, Number(typed.current) - 1)), now: 0 });
        typed.current = "";
      } else if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(k)) go(1);
      else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(k)) go(-1);
      else if (k === "Home") setPlace({ at: 0, now: 0 });
      else if (k === "End") setPlace({ at: last, now: 0 });
      else if (k === "b" || k === "B" || k === ".") setBlack((v) => !v);
      else if (k === "l" || k === "L") setMode((m) => (m === "laser" ? "" : "laser"));
      else if (k === "p" || k === "P") setMode((m) => (m === "pen" ? "" : "pen"));
      else return false;
      return true;
    },
    [go, last],
  );

  const leave = useRef(() => undefined as void);
  useEffect(() => {
    leave.current = () => onClose(slide.id);
  });
  useEffect(() => {
    if (!show.every) return;
    const timer = setInterval(() => go(1), show.every * 1000);
    return () => clearInterval(timer);
  }, [show.every, go]);
  useEffect(() => {
    const el = box.current!;
    const fit = () => setSize({ w: window.innerWidth, h: window.innerHeight });
    fit();
    el.focus();
    window.addEventListener("resize", fit);
    let full = false;
    // Refused on some phones: the show then simply fills the window.
    void el.requestFullscreen?.().then(
      () => (full = true),
      () => undefined,
    );
    const change = () => {
      if (full && !document.fullscreenElement) leave.current();
    };
    document.addEventListener("fullscreenchange", change);
    return () => {
      window.removeEventListener("resize", fit);
      document.removeEventListener("fullscreenchange", change);
      if (document.fullscreenElement) void document.exitFullscreen();
    };
  }, []);

  const scale = Math.min(size.w / W, size.h / H);
  const stage = useRef<HTMLDivElement>(null);
  const point = (e: React.PointerEvent) => {
    const b = stage.current!.getBoundingClientRect();
    return { x: (e.clientX - b.left) / scale, y: (e.clientY - b.top) / scale };
  };
  const lines = ink[slide.id] ?? [];
  const button =
    "flex size-10 items-center justify-center rounded-full bg-black/50 text-white hover:bg-black/80 aria-pressed:bg-brand pointer-coarse:size-12 disabled:opacity-30";
  return (
    <div
      ref={box}
      role="dialog"
      aria-modal="true"
      aria-label={w.present}
      tabIndex={-1}
      className={`group fixed inset-0 z-[100] flex touch-none items-center justify-center bg-black outline-none ${
        mode === "laser" ? "cursor-none" : mode === "pen" ? "cursor-crosshair" : ""
      }`}
      onKeyDown={(e) => {
        e.stopPropagation();
        if (e.key === "Escape") onClose(slide.id);
        else if (e.ctrlKey || e.metaKey || !key(e.key)) return;
        e.preventDefault();
      }}
      onPointerDown={(e) => {
        swipe.current = e.clientX;
        if (mode !== "pen" || (e.target as HTMLElement).closest("button")) return;
        const p = point(e);
        setInk({ ...ink, [slide.id]: [...lines, `M${p.x},${p.y}`] });
      }}
      onPointerMove={(e) => {
        if (mode === "laser") setSpot(point(e));
        if (mode !== "pen" || !e.buttons || !lines.length) return;
        const p = point(e);
        setInk({ ...ink, [slide.id]: [...lines.slice(0, -1), `${lines[lines.length - 1]}L${p.x},${p.y}`] });
      }}
      onClick={(e) => {
        if (mode === "pen" || (e.target as HTMLElement).closest("button, a")) return;
        go(e.clientX - swipe.current > 40 ? -1 : 1);
      }}
    >
      <div ref={stage} className="relative overflow-hidden" style={{ width: W * scale, height: H * scale }}>
        <div
          key={slide.id}
          className="office-shared-anim"
          style={{ animationName: slide.trans && slide.trans !== "fade" ? `office-t-${slide.trans}` : "office-fade" }}
        >
          <div style={{ transform: `scale(${scale})`, transformOrigin: "0 0", width: W, height: H }}>
            <SlideView
              slide={slide}
              theme={deck.theme}
              locale={locale}
              now={place.now}
              number={deck.numbers ? all.slides.indexOf(slide) + 1 : undefined}
            />
          </div>
        </div>
        <svg viewBox={`0 0 ${W} ${H}`} className="pointer-events-none absolute inset-0 size-full" aria-hidden>
          {lines.map((d, i) => (
            <path key={i} d={d} fill="none" stroke="#e11d48" strokeWidth={5} strokeLinecap="round" />
          ))}
          {mode === "laser" && spot && (
            <>
              <circle cx={spot.x} cy={spot.y} r={18} fill="#ef4444" opacity={0.3} />
              <circle cx={spot.x} cy={spot.y} r={8} fill="#ef4444" />
            </>
          )}
        </svg>
      </div>
      {black && <div className="absolute inset-0 bg-black" />}
      <div className="absolute end-4 bottom-4 flex items-center gap-2 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100 pointer-coarse:opacity-100">
        <button
          type="button"
          className={button}
          aria-label={x.pointer}
          title={x.pointer}
          aria-pressed={mode === "laser"}
          onClick={() => key("l")}
        >
          <Target className="size-5" aria-hidden />
        </button>
        <button
          type="button"
          className={button}
          aria-label={x.pen}
          title={x.pen}
          aria-pressed={mode === "pen"}
          onClick={() => key("p")}
        >
          <PenLine className="size-5" aria-hidden />
        </button>
        {lines.length > 0 && (
          <button
            type="button"
            className={button}
            aria-label={x.wipePen}
            title={x.wipePen}
            onClick={() => setInk({ ...ink, [slide.id]: [] })}
          >
            <Eraser className="size-5" aria-hidden />
          </button>
        )}
        <button
          type="button"
          className={button}
          aria-label={x.black}
          title={x.black}
          aria-pressed={black}
          onClick={() => key("b")}
        >
          <Moon className="size-5" aria-hidden />
        </button>
        <button
          type="button"
          className={button}
          aria-label={w.previous}
          disabled={at === 0 && place.now === 0}
          onClick={() => go(-1)}
        >
          <ChevronLeft className="size-5" aria-hidden />
        </button>
        <label className="flex items-center rounded-full bg-black/50 px-2 text-sm text-white tabular-nums">
          <select
            className="cursor-pointer bg-transparent py-2"
            aria-label={x.goTo}
            value={at}
            onChange={(e) => {
              setPlace({ at: Number(e.target.value), now: 0 });
              box.current?.focus();
            }}
          >
            {deck.slides.map((s, i) => (
              <option key={s.id} value={i} className="text-black">
                {i + 1}
              </option>
            ))}
          </select>
          / {last + 1}
        </label>
        <button
          type="button"
          className={button}
          aria-label={w.next}
          disabled={!loop && at === last && place.now >= steps(slide).last}
          onClick={() => go(1)}
        >
          <ChevronRight className="size-5" aria-hidden />
        </button>
        <button type="button" className={button} aria-label={w.close} onClick={() => onClose(slide.id)}>
          <X className="size-5" aria-hidden />
        </button>
      </div>
      {show.presenter && !show.presenter.closed && (
        <Presenter
          win={show.presenter}
          deck={deck}
          at={at}
          now={place.now}
          locale={locale}
          w={w}
          onGo={go}
          onKey={(k) => (k === "Escape" ? (onClose(slide.id), true) : key(k))}
        />
      )}
    </div>
  );
}
