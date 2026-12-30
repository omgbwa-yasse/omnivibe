"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import type { DeckJson } from "./model";
import { moreWords } from "./more-words";
import { ScaledSlide } from "./view";
import type { SlideWords } from "./words";

/** Opened by the click itself: later, browsers would block it. */
export function openPresenter(title: string): Window | null {
  const win = window.open("", "omni-presenter", "popup,width=1100,height=720");
  if (!win) return null;
  win.document.body.replaceChildren();
  win.document.title = title;
  win.document.head.querySelectorAll("style, link").forEach((el) => el.remove());
  document.querySelectorAll('style, link[rel="stylesheet"]').forEach((el) => {
    const copy = el.cloneNode(true) as HTMLElement;
    // Addresses must be complete: the new window has no address of its own.
    if (el instanceof HTMLLinkElement) copy.setAttribute("href", el.href);
    win.document.head.append(copy);
  });
  win.document.documentElement.className = document.documentElement.className;
  win.document.documentElement.lang = document.documentElement.lang;
  win.document.body.className = "bg-gray-950 text-white";
  return win;
}

const clock = (s: number) =>
  [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map((n) => String(n).padStart(2, "0")).join(":");

/** Second window for the speaker: current slide, next one, notes and time. */
export function Presenter({
  win,
  deck,
  at,
  now,
  locale,
  w,
  onGo,
  onKey,
}: {
  win: Window;
  deck: DeckJson;
  at: number;
  now: number;
  locale: string;
  w: SlideWords;
  onGo: (by: 1 | -1) => void;
  onKey: (key: string) => boolean;
}) {
  const x = moreWords(locale);
  const [seconds, setSeconds] = useState(0);
  const [running, setRunning] = useState(true);
  const [size, setSize] = useState(20);
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [running]);
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).tagName !== "BUTTON" && onKey(e.key)) e.preventDefault();
    };
    win.addEventListener("keydown", press);
    return () => win.removeEventListener("keydown", press);
  }, [win, onKey]);
  const slide = deck.slides[at];
  const next = deck.slides[at + 1];
  const button = "rounded-md bg-gray-800 px-3 py-2 text-sm hover:bg-gray-700 disabled:opacity-40";
  return createPortal(
    <div className="grid h-dvh grid-cols-[640px_minmax(0,1fr)] gap-5 overflow-auto p-5">
      <div className="grid content-start gap-3">
        <div className="flex items-center gap-2">
          <b className="me-auto text-2xl tabular-nums">{clock(seconds)}</b>
          <button type="button" className={button} onClick={() => setRunning(!running)}>
            {running ? x.pause : x.resume}
          </button>
          <button type="button" className={button} onClick={() => setSeconds(0)}>
            {x.restart}
          </button>
        </div>
        <ScaledSlide width={640} slide={slide} theme={deck.theme} locale={locale} now={now} />
        <div className="flex items-center gap-2">
          <button type="button" className={button} onClick={() => onGo(-1)}>
            {w.previous}
          </button>
          <button type="button" className={button} onClick={() => onGo(1)}>
            {w.next}
          </button>
          <span className="tabular-nums">
            {at + 1} / {deck.slides.length}
          </span>
        </div>
        <p className="text-sm text-gray-400">{next ? x.nextOne : x.theEnd}</p>
        {next && <ScaledSlide width={300} slide={next} theme={deck.theme} locale={locale} />}
      </div>
      <div className="flex min-h-0 flex-col gap-3">
        <div className="flex items-center gap-2">
          <b className="me-auto">{x.showNotes}</b>
          <button
            type="button"
            className={button}
            aria-label={x.smaller}
            onClick={() => setSize((s) => Math.max(12, s - 2))}
          >
            A−
          </button>
          <button
            type="button"
            className={button}
            aria-label={x.bigger}
            onClick={() => setSize((s) => Math.min(48, s + 2))}
          >
            A+
          </button>
        </div>
        <p
          className="min-h-0 flex-1 overflow-y-auto leading-relaxed whitespace-pre-wrap"
          style={{ fontSize: size, color: slide.notes ? undefined : "#9aa4b5" }}
        >
          {slide.notes || x.noNotes}
        </p>
      </div>
    </div>,
    win.document.body,
  );
}
