"use client";

import type { LucideIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";

export function Tool({
  icon: Icon,
  label,
  active,
  disabled,
  onClick,
  children,
}: {
  icon?: LucideIcon;
  label: string;
  active?: boolean;
  disabled?: boolean;
  onClick: () => void;
  children?: React.ReactNode;
}) {
  return (
    <button
      type="button"
      title={label}
      aria-label={label}
      aria-pressed={active}
      disabled={disabled}
      // The selection of the editor must survive the click.
      onMouseDown={(e) => e.preventDefault()}
      onClick={onClick}
      className={`inline-flex h-8 min-w-8 shrink-0 items-center justify-center gap-1 rounded-md px-1.5 text-sm hover:bg-gray-100 disabled:opacity-40 dark:hover:bg-gray-800 pointer-coarse:h-11 pointer-coarse:min-w-11 ${
        active ? "bg-brand-subtle text-brand" : ""
      }`}
    >
      {Icon && <Icon className="size-4" aria-hidden />}
      {children}
    </button>
  );
}

export const FONTS = ["Arial", "Calibri", "Cambria", "Courier New", "Georgia", "Times New Roman", "Verdana"];

export const Sep = () => <span className="mx-1 h-5 w-px shrink-0 bg-line" aria-hidden />;

/** One row of tools; it scrolls sideways on narrow screens. */
export function Toolbar({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div
      role="toolbar"
      aria-label={label}
      className="flex shrink-0 items-center gap-0.5 overflow-x-auto border-b border-line bg-surface px-2 py-1 md:flex-wrap md:overflow-visible"
    >
      {children}
    </div>
  );
}

/** Button opening a small panel under it. Placed with `fixed`, so a scrolling toolbar does not cut it. */
export function Menu({
  icon: Icon,
  label,
  text,
  disabled,
  children,
}: {
  icon?: LucideIcon;
  label: string;
  text?: React.ReactNode;
  disabled?: boolean;
  children: (close: () => void) => React.ReactNode;
}) {
  const [at, setAt] = useState<{ left: number; top: number } | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const close = () => setAt(null);
  useEffect(() => {
    if (!at) return;
    const away = (e: PointerEvent) => {
      if (!box.current?.contains(e.target as Node) && !button.current?.contains(e.target as Node)) setAt(null);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setAt(null);
      button.current?.focus();
    };
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", key);
    };
  }, [at]);
  return (
    <>
      <button
        ref={button}
        type="button"
        title={label}
        aria-label={label}
        aria-haspopup="true"
        aria-expanded={!!at}
        disabled={disabled}
        onMouseDown={(e) => e.preventDefault()}
        onClick={() => {
          if (at) return setAt(null);
          const r = button.current!.getBoundingClientRect();
          // Inside a zoomed part of the page, fixed positions are zoomed too.
          const zoom = r.height / button.current!.offsetHeight || 1;
          setAt({
            left: Math.max(8, Math.min(r.left, window.innerWidth - 272)) / zoom,
            top: (r.bottom + 4) / zoom,
          });
        }}
        className="inline-flex h-8 shrink-0 items-center gap-1 rounded-md px-1.5 text-sm hover:bg-gray-100 disabled:opacity-40 aria-expanded:bg-gray-100 dark:hover:bg-gray-800 dark:aria-expanded:bg-gray-800 pointer-coarse:h-11 pointer-coarse:min-w-11"
      >
        {Icon && <Icon className="size-4" aria-hidden />}
        {text}
        {text !== undefined && (
          <span aria-hidden className="text-[10px] text-muted">
            {"\u25be"}
          </span>
        )}
      </button>
      {at && (
        <div
          ref={box}
          style={{ left: at.left, top: at.top, maxHeight: `calc(100dvh - ${at.top + 12}px)` }}
          className="fixed z-50 flex w-64 flex-col overflow-y-auto rounded-lg border border-line bg-surface p-1.5 shadow-lg"
        >
          {children(close)}
        </div>
      )}
    </>
  );
}

export function MenuItem({
  icon: Icon,
  onClick,
  danger,
  active,
  disabled,
  children,
}: {
  icon?: LucideIcon;
  onClick: () => void;
  danger?: boolean;
  active?: boolean;
  disabled?: boolean;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onMouseDown={(e) => e.preventDefault()}
      onClick={onClick}
      className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-start text-sm hover:bg-gray-100 disabled:opacity-40 dark:hover:bg-gray-800 pointer-coarse:py-3 ${
        danger ? "text-danger-text dark:text-red-300" : ""
      } ${active ? "bg-brand-subtle font-medium text-brand" : ""}`}
    >
      {Icon && <Icon className="size-4 shrink-0" aria-hidden />}
      <span className="min-w-0 flex-1">{children}</span>
    </button>
  );
}

export const PALETTE = [
  ["#17202e", "#5b6678", "#9aa4b5", "#ffffff"],
  ["#b91c1c", "#c2410c", "#a16207", "#15803d"],
  ["#0f766e", "#0369a1", "#1d4ed8", "#7c3aed"],
  ["#fde2e2", "#fdeccf", "#fdf6c3", "#dcf5e3"],
  ["#d3f1ee", "#dbeafe", "#e9e1fd", "#fce1ef"],
].flat();

export function Colors({
  value,
  none,
  onPick,
}: {
  value?: string;
  none: string;
  onPick: (color: string | null) => void;
}) {
  return (
    <>
      <div className="grid grid-cols-8 gap-1 p-1">
        {PALETTE.map((c) => (
          <button
            key={c}
            type="button"
            aria-label={c}
            aria-pressed={value === c}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => onPick(c)}
            style={{ background: c }}
            className={`size-6 rounded border border-gray-400 ${value === c ? "ring-2 ring-brand" : ""}`}
          />
        ))}
      </div>
      <MenuItem onClick={() => onPick(null)}>{none}</MenuItem>
    </>
  );
}
