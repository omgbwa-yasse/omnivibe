"use client";

import { useEditorState, type Editor } from "@tiptap/react";
import { AtSign, Calendar, File, LayoutTemplate, type LucideIcon } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { call } from "../api";
import { KIND } from "../kinds";
import type { DocCard, Person } from "../types";
import { building, choiceChip, dateChip, isoDay, longDate, type BlockName } from "./actions";
import type { RichWords } from "./words";

type Item = { key: string; section: string; label: string; hint?: string; icon: LucideIcon; run: () => void };
export type KeyTaker = React.RefObject<((e: KeyboardEvent) => boolean) | null>;

/** « @ » typed in the text: people, documents, dates and ready-made blocks. */
export function AtMenu({
  editor,
  entity,
  locale,
  w,
  keysRef,
}: {
  editor: Editor;
  entity: number;
  locale: string;
  w: RichWords;
  keysRef: KeyTaker;
}) {
  const at = useEditorState({
    editor,
    selector: ({ editor: e }) => {
      const { $from, empty } = e.state.selection;
      if (!empty || !e.isFocused || $from.parent.type.name === "codeBlock") return null;
      const before = $from.parent.textBetween(0, $from.parentOffset, undefined, "\ufffc");
      const m = /(?:^|[\s(])@([\p{L}\p{N}._-]{0,30})$/u.exec(before);
      return m ? { q: m[1], from: $from.pos - m[1].length - 1, to: $from.pos } : null;
    },
  });
  const [found, setFound] = useState<{ q: string; people: Person[]; docs: DocCard[] }>({ q: "", people: [], docs: [] });
  const [shut, setShut] = useState(-1);
  const [on, setOn] = useState(0);
  const q = at?.q ?? null;
  const open = !!at && at.from !== shut;
  useEffect(() => {
    if (q === null || !open) return;
    let off = false;
    const timer = setTimeout(() => {
      const p = new URLSearchParams({ entity: String(entity), q });
      void Promise.all([
        call<{ people: Person[] }>("GET", `people?${p}`).then(
          (r) => r.people,
          () => [],
        ),
        call<{ documents: DocCard[] }>("GET", `home?${q ? p : `entity=${entity}&view=recent`}`).then(
          (r) => r.documents,
          () => [],
        ),
      ]).then(([people, docs]) => !off && setFound({ q, people: people.slice(0, 5), docs: docs.slice(0, 5) }));
    }, 180);
    return () => {
      off = true;
      clearTimeout(timer);
    };
  }, [q, open, entity]);

  const put = (content: unknown[], block = false) => {
    if (!at) return;
    const chain = editor.chain().focus().deleteRange({ from: at.from, to: at.to });
    if (block) chain.insertContent(content as never).run();
    else chain.insertContent([...content, { type: "text", text: " " }] as never).run();
  };
  const fits = (s: string) => s.toLocaleLowerCase().includes((q ?? "").toLocaleLowerCase());
  const chip = (kind: string, label: string, value: string) => ({
    type: "chip",
    attrs: { kind, label, value, options: "" },
  });
  const items: Item[] = open
    ? [
        ...found.people.map((p) => ({
          key: `p${p.id}`,
          section: w.people,
          label: p.name,
          hint: `@${p.username}`,
          icon: AtSign,
          run: () => put([chip("person", p.name, p.username)]),
        })),
        ...(
          [
            [w.today, 0],
            [w.tomorrow, 1],
          ] as const
        )
          .filter(([l]) => fits(l) || fits(w.date))
          .map(([label, plus]) => ({
            key: label,
            section: w.dates,
            label,
            hint: longDate(isoDay(plus), locale),
            icon: Calendar,
            run: () => put([dateChip(isoDay(plus), locale)]),
          })),
        ...(["meeting", "email", "tracker", "decisions"] as BlockName[])
          .filter((b) => fits(w[b]))
          .map((b) => ({
            key: b,
            section: w.blocks,
            label: w[b],
            icon: LayoutTemplate,
            run: () => put(building(b, locale), true),
          })),
        ...(fits(w.dropdown)
          ? [
              {
                key: "dd",
                section: w.blocks,
                label: w.dropdown,
                icon: LayoutTemplate,
                run: () => put([choiceChip(w.dropdownDefault)]),
              },
            ]
          : []),
        ...found.docs.map((d) => ({
          key: `d${d.id}`,
          section: w.files,
          label: d.name,
          icon: KIND[d.kind]?.icon ?? File,
          run: () => put([chip("file", d.name, `/office/${d.id}`)]),
        })),
      ]
    : [];
  const pick = Math.min(on, Math.max(0, items.length - 1));
  const list = useRef<HTMLUListElement>(null);
  useEffect(() => {
    keysRef.current = !open
      ? null
      : (e) => {
          if (e.key === "Escape") setShut(at!.from);
          else if (!items.length) return false;
          else if (e.key === "ArrowDown") setOn((pick + 1) % items.length);
          else if (e.key === "ArrowUp") setOn((pick + items.length - 1) % items.length);
          else if (e.key === "Enter" || e.key === "Tab") {
            items[pick].run();
            setOn(0);
          } else return false;
          return true;
        };
    list.current?.querySelector("[aria-selected=true]")?.scrollIntoView({ block: "nearest" });
  });
  if (!open || !at) return null;
  const c = editor.view.coordsAtPos(Math.min(at.from, editor.state.doc.content.size));
  const up = c.bottom > window.innerHeight - 330;
  return (
    <ul
      ref={list}
      role="listbox"
      aria-label={w.insert}
      className="fixed z-50 max-h-80 w-72 overflow-y-auto rounded-lg border border-line bg-surface p-1.5 text-sm text-fg shadow-lg"
      style={{
        left: Math.max(8, Math.min(c.left, window.innerWidth - 296)),
        ...(up ? { bottom: window.innerHeight - c.top + 4 } : { top: c.bottom + 4 }),
      }}
    >
      {items.map((x, i) => (
        <li key={x.key} role="option" aria-selected={i === pick}>
          {x.section !== items[i - 1]?.section && <p className="px-2 pt-1.5 text-xs text-muted">{x.section}</p>}
          <button
            type="button"
            onMouseDown={(e) => e.preventDefault()}
            onMouseEnter={() => setOn(i)}
            onClick={x.run}
            className={`flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-start ${i === pick ? "bg-brand-subtle text-brand" : ""}`}
          >
            <x.icon className="size-4 shrink-0" aria-hidden />
            <span className="min-w-0 flex-1 truncate">{x.label}</span>
            {x.hint && <span className="truncate text-xs text-muted">{x.hint}</span>}
          </button>
        </li>
      ))}
      {!items.length && <li className="px-2 py-1.5 text-muted">{w.nothing}</li>}
    </ul>
  );
}

/** Small panel of a date, a dropdown, a person or a document placed in the text. */
export function ChipPanel({
  editor,
  pos,
  box,
  locale,
  w,
  canEdit,
  onClose,
}: {
  editor: Editor;
  pos: number;
  box: DOMRect;
  locale: string;
  w: RichWords;
  canEdit: boolean;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const away = (e: PointerEvent) => !ref.current?.contains(e.target as Node) && onClose();
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", esc);
    };
  }, [onClose]);
  const node = editor.state.doc.nodeAt(pos);
  if (node?.type.name !== "chip") return null;
  const a = node.attrs as { kind: string; label: string; value: string; options: string };
  const set = (patch: Partial<typeof a>) =>
    editor.view.dispatch(editor.state.tr.setNodeMarkup(pos, undefined, { ...a, ...patch }));
  return (
    <div
      ref={ref}
      className="fixed z-50 w-64 rounded-lg border border-line bg-surface p-2 text-sm text-fg shadow-lg"
      style={{
        left: Math.max(8, Math.min(box.left, window.innerWidth - 264)),
        top: Math.min(box.bottom + 4, window.innerHeight - 220),
      }}
    >
      {a.kind === "date" ? (
        <input
          type="date"
          className="input"
          aria-label={w.date}
          value={a.value}
          disabled={!canEdit}
          onChange={(e) => e.target.value && set({ value: e.target.value, label: longDate(e.target.value, locale) })}
        />
      ) : a.kind === "choice" ? (
        <>
          {a.options.split("|").map((o) => (
            <button
              key={o}
              type="button"
              disabled={!canEdit}
              className={`block w-full rounded-md px-2 py-1.5 text-start hover:bg-gray-100 dark:hover:bg-gray-800 ${o === a.label ? "font-medium text-brand" : ""}`}
              onClick={() => (set({ label: o }), onClose())}
            >
              {o}
            </button>
          ))}
          {canEdit && (
            <label className="mt-2 grid gap-1 border-t border-line pt-2 text-xs">
              {w.dropdownAsk}
              <input
                className="input h-8"
                defaultValue={a.options.split("|").join(", ")}
                onBlur={(e) => {
                  const list = e.target.value
                    .split(",")
                    .map((x) => x.trim())
                    .filter(Boolean);
                  if (list.length) set({ options: list.join("|"), label: list.includes(a.label) ? a.label : list[0] });
                }}
              />
            </label>
          )}
        </>
      ) : a.kind === "file" && /^\/office\/\d+$/.test(a.value) ? (
        <a href={a.value} className="text-brand underline">
          {w.openLink} : {a.label}
        </a>
      ) : (
        <p>
          {a.label} <span className="text-muted">@{a.value}</span>
        </p>
      )}
    </div>
  );
}
