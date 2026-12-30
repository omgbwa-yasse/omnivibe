"use client";

import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { H, W, type DeckJson } from "./model";
import { SlideView } from "./view";
import type { SlideWords } from "./words";

/** Full-screen show: arrows, space, click or swipe; Escape leaves. */
export function Present({
  deck,
  start,
  locale,
  w,
  onClose,
}: {
  deck: DeckJson;
  start: number;
  locale: string;
  w: SlideWords;
  onClose: (at: number) => void;
}) {
  const [at, setAt] = useState(start);
  const [size, setSize] = useState({ w: 1280, h: 720 });
  const box = useRef<HTMLDivElement>(null);
  const swipe = useRef(0);
  const last = deck.slides.length - 1;
  const i = Math.min(at, last);
  const go = (by: number) => setAt((n) => Math.max(0, Math.min(last, n + by)));

  const leave = useRef(() => undefined as void);
  useEffect(() => {
    leave.current = () => onClose(i);
  });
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
  const button =
    "flex size-10 items-center justify-center rounded-full bg-black/50 text-white hover:bg-black/80 pointer-coarse:size-12 disabled:opacity-30";
  return (
    <div
      ref={box}
      role="dialog"
      aria-modal="true"
      aria-label={w.present}
      tabIndex={-1}
      className="group fixed inset-0 z-[100] flex items-center justify-center bg-black outline-none"
      onKeyDown={(e) => {
        e.stopPropagation();
        if (["ArrowRight", "ArrowDown", "PageDown", " ", "Enter"].includes(e.key)) go(1);
        else if (["ArrowLeft", "ArrowUp", "PageUp", "Backspace"].includes(e.key)) go(-1);
        else if (e.key === "Home") setAt(0);
        else if (e.key === "End") setAt(last);
        else if (e.key === "Escape") onClose(i);
        else return;
        e.preventDefault();
      }}
      onPointerDown={(e) => (swipe.current = e.clientX)}
      onClick={(e) => {
        if ((e.target as HTMLElement).closest("button, a")) return;
        const moved = e.clientX - swipe.current;
        go(moved > 40 ? -1 : 1);
      }}
    >
      <div style={{ width: W * scale, height: H * scale }}>
        <div
          key={i}
          className="animate-[office-fade_200ms_ease-out] motion-reduce:animate-none"
          style={{ transform: `scale(${scale})`, transformOrigin: "0 0" }}
        >
          <SlideView slide={deck.slides[i]} theme={deck.theme} locale={locale} />
        </div>
      </div>
      <div className="absolute end-4 bottom-4 flex items-center gap-2 opacity-0 transition-opacity group-hover:opacity-100 focus-within:opacity-100 pointer-coarse:opacity-100">
        <button type="button" className={button} aria-label={w.previous} disabled={i === 0} onClick={() => go(-1)}>
          <ChevronLeft className="size-5" aria-hidden />
        </button>
        <span className="min-w-14 text-center text-sm text-white tabular-nums" aria-live="polite">
          {i + 1} / {last + 1}
        </span>
        <button type="button" className={button} aria-label={w.next} disabled={i === last} onClick={() => go(1)}>
          <ChevronRight className="size-5" aria-hidden />
        </button>
        <button type="button" className={button} aria-label={w.close} onClick={() => onClose(i)}>
          <X className="size-5" aria-hidden />
        </button>
      </div>
    </div>
  );
}
