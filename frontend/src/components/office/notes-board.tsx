"use client";

import {
  Archive,
  ArchiveRestore,
  Bell,
  BellRing,
  CheckSquare,
  Copy,
  Ellipsis,
  FileText,
  ImagePlus,
  Lightbulb,
  Palette,
  Pencil,
  Pin,
  PinOff,
  Plus,
  Search,
  Share2,
  Tag,
  Trash2,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useT } from "@/i18n/client";

import { call, OfficeError } from "./api";
import { Dialog } from "./dialog";
import { DrawDialog } from "./draw-dialog";
import { pair } from "./pair";
import { ShareDialog } from "./share-dialog";
import { TagsField } from "./tags-field";
import { wordsOf } from "./text";
import { Menu, MenuItem, Tool } from "./toolbar";
import type { DocCard, Home } from "./types";

const words = pair({
  notes: ["Notes", "Notes"],
  reminders: ["Rappels", "Reminders"],
  away: ["Archivées", "Archived"],
  search: ["Rechercher dans les notes", "Search the notes"],
  write: ["Écrire une note… (#étiquette)", "Write a note… (#label)"],
  title: ["Titre", "Title"],
  item: ["Élément de la liste", "List item"],
  checklist: ["Liste à cocher", "Checklist"],
  drawing: ["Dessin", "Drawing"],
  image: ["Image", "Picture"],
  save: ["Enregistrer", "Save"],
  pinned: ["Épinglées", "Pinned"],
  others: ["Autres", "Others"],
  pin: ["Épingler", "Pin"],
  unpin: ["Désépingler", "Unpin"],
  putAway: ["Archiver", "Archive"],
  takeBack: ["Désarchiver", "Unarchive"],
  remind: ["Rappel", "Reminder"],
  today: ["Ce soir, 18 h", "This evening, 6 pm"],
  tomorrow: ["Demain, 8 h", "Tomorrow, 8 am"],
  nextWeek: ["Lundi prochain, 8 h", "Next Monday, 8 am"],
  when: ["Date et heure", "Date and time"],
  repeat: ["Répéter", "Repeat"],
  never: ["Jamais", "Never"],
  day: ["Chaque jour", "Every day"],
  week: ["Chaque semaine", "Every week"],
  month: ["Chaque mois", "Every month"],
  year: ["Chaque année", "Every year"],
  dropReminder: ["Retirer le rappel", "Remove the reminder"],
  color: ["Couleur", "Colour"],
  noColor: ["Sans couleur", "No colour"],
  labels: ["Étiquettes", "Labels"],
  allLabels: ["Toutes", "All"],
  editLabels: ["Gérer les étiquettes", "Manage labels"],
  rename: ["Renommer", "Rename"],
  drop: ["Supprimer", "Delete"],
  toWord: ["Copier dans Word", "Copy to Word"],
  copy: ["Dupliquer", "Duplicate"],
  share: ["Collaborateurs", "Collaborators"],
  trash: ["Mettre à la corbeille", "Move to trash"],
  open: ["Ouvrir", "Open"],
  more: ["Plus d'actions", "More actions"],
  more_lines: ["…", "…"],
  empty: ["Vos notes apparaîtront ici.", "Your notes will show here."],
  emptyAway: ["Aucune note archivée.", "No archived note."],
  emptyReminders: ["Aucun rappel prévu.", "No reminder planned."],
  nothing: ["Aucune note ne correspond.", "No note matches."],
  close: ["Fermer", "Close"],
  saved: ["Note archivée", "Note archived"],
  undo: ["Annuler", "Undo"],
  document: ["Tous mes documents", "All my documents"],
});
type W = ReturnType<typeof words>;
export type NoteCard = DocCard & { lines: { t: string; done: boolean | null }[]; picture: string };
type Box = "notes" | "reminders" | "away";
const BOXES: { id: Box; icon: LucideIcon }[] = [
  { id: "notes", icon: Lightbulb },
  { id: "reminders", icon: Bell },
  { id: "away", icon: Archive },
];
/** Light backgrounds: the text of a coloured note is always dark. */
const COLORS = [
  "#fde2e2",
  "#fdeccf",
  "#fdf6c3",
  "#dcf5e3",
  "#d3f1ee",
  "#dbeafe",
  "#e9e1fd",
  "#fce1ef",
  "#efe6dc",
  "#e8ebf0",
];
const LABEL = /(?:^|\s)#([\p{L}\d][\p{L}\d_-]{0,39})/gu;
export const labelsOf = (text: string) => [...new Set([...text.matchAll(LABEL)].map((m) => m[1]))];

const at = (days: number, hour: number) => {
  const d = new Date();
  d.setDate(d.getDate() + days);
  d.setHours(hour, 0, 0, 0);
  return d;
};
/** Value of a « datetime-local » field, in the time zone of the person. */
const local = (d: Date) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export function NotesBoard({ initial, entity, box }: { initial: Home; entity: number; box: Box }) {
  const { locale } = useT();
  const w = words(locale);
  const router = useRouter();
  const [home, setHome] = useState(initial);
  const [seen, setSeen] = useState(initial);
  if (initial !== seen) {
    setSeen(initial);
    setHome(initial);
  }
  const notes = home.documents as NoteCard[];
  const [q, setQ] = useState("");
  const [label, setLabel] = useState("");
  const [color, setColor] = useState("");
  const [error, setError] = useState("");
  const [undo, setUndo] = useState<NoteCard | null>(null);
  const [ask, setAsk] = useState<{ do: "remind" | "tags" | "share"; note: NoteCard } | { do: "labels" } | null>(null);

  const load = useCallback(async () => {
    setHome(await call<Home>("GET", `home?${new URLSearchParams({ entity: String(entity), view: "notes", box })}`));
  }, [entity, box]);
  const act = async (fn: () => Promise<unknown>): Promise<boolean> => {
    setError("");
    try {
      await fn();
      await load();
      return true;
    } catch (e) {
      setError((e instanceof OfficeError && e.message) || wordsOf(locale).error);
      return false;
    }
  };
  const keep = (n: NoteCard, body: Record<string, unknown>) => act(() => call("POST", `doc/${n.id}/do/keep`, body));
  useEffect(() => {
    if (!undo) return;
    const timer = setTimeout(() => setUndo(null), 6000);
    return () => clearTimeout(timer);
  }, [undo]);

  const labels = useMemo(
    () => [...new Set((home.documents as NoteCard[]).flatMap((n) => n.tags))].sort((a, b) => a.localeCompare(b)),
    [home],
  );
  const fold = (t: string) => t.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const list = notes.filter(
    (n) =>
      (!label || n.tags.includes(label)) &&
      (!color || n.color === color) &&
      (!q || fold([n.name, ...n.tags, ...n.lines.map((l) => l.t), n.excerpt].join(" ")).includes(fold(q))),
  );
  const pinned = list.filter((n) => n.pinned);
  const others = list.filter((n) => !n.pinned);
  const mosaic = (items: NoteCard[]) => (
    <ul className="gap-3 sm:columns-2 lg:columns-3 xl:columns-4 2xl:columns-5">
      {items.map((n) => (
        <Card
          key={n.id}
          n={n}
          w={w}
          locale={locale}
          word={home.kinds.some((k) => k.code === "word")}
          onKeep={(body) => {
            void keep(n, body);
            if (body.away) setUndo(n);
          }}
          onColor={(c) => void act(() => call("PATCH", `doc/${n.id}`, { color: c }))}
          onDo={(action, body) =>
            void act(async () => {
              const d = await call<DocCard>("POST", `doc/${n.id}/do/${action}`, body);
              if (body?.kind) router.push(`/office/${d.id}`);
            })
          }
          onAsk={(what) => setAsk({ do: what, note: n })}
          onLabel={setLabel}
        />
      ))}
    </ul>
  );

  return (
    <div className="p-3 md:p-5">
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <h1 className="sr-only">{w.notes}</h1>
        <nav aria-label={w.notes} className="me-auto flex flex-wrap gap-1">
          {BOXES.map(({ id, icon: Icon }) => (
            <Link
              key={id}
              href={id === "notes" ? "/office?view=notes" : `/office?view=notes&box=${id}`}
              aria-current={box === id ? "page" : undefined}
              className={`flex items-center gap-2 rounded-md px-3 py-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 pointer-coarse:py-2.5 ${box === id ? "bg-brand-subtle font-medium text-brand" : ""}`}
            >
              <Icon className="size-4" aria-hidden />
              {w[id]}
            </Link>
          ))}
          <Link href="/office" className="flex items-center rounded-md px-3 py-1.5 text-brand hover:underline">
            {w.document}
          </Link>
        </nav>
        <div className="relative w-full sm:w-64">
          <Search className="absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
          <input
            type="search"
            className="input ps-8"
            aria-label={w.search}
            placeholder={w.search}
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
      </div>

      {error && (
        <p role="alert" className="mb-3 rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">
          {error}
        </p>
      )}
      {box === "notes" && home.can_add && home.kinds.some((k) => k.code === "note") && (
        <QuickNote
          w={w}
          label={label}
          onSave={(body, picture, pin) =>
            act(async () => {
              const d = await call<DocCard>("POST", `new?entity=${entity}`, { kind: "note", ...body });
              if (picture) {
                const form = new FormData();
                form.append("file", picture);
                const { src } = await call<{ src: string }>("POST", `doc/${d.id}/assets`, form);
                await addPicture(d.id, body.content, src);
              }
              if (pin) await call("POST", `doc/${d.id}/do/keep`, { pinned: true });
            })
          }
        />
      )}

      {(labels.length > 0 || notes.some((n) => n.color)) && (
        <div className="mb-4 flex flex-wrap items-center gap-1.5">
          {labels.length > 0 && (
            <>
              {["", ...labels].map((t) => (
                <button
                  key={t}
                  type="button"
                  aria-pressed={label === t}
                  onClick={() => setLabel(t)}
                  className={`rounded-full border px-3 py-1 text-sm pointer-coarse:py-2 ${label === t ? "border-brand bg-brand-subtle font-medium text-brand" : "border-line hover:border-brand"}`}
                >
                  {t || w.allLabels}
                </button>
              ))}
              <Tool icon={Pencil} label={w.editLabels} onClick={() => setAsk({ do: "labels" })} />
            </>
          )}
          <span className="ms-auto flex gap-1">
            {COLORS.filter((c) => notes.some((n) => n.color === c)).map((c) => (
              <button
                key={c}
                type="button"
                aria-label={`${w.color} ${c}`}
                aria-pressed={color === c}
                onClick={() => setColor(color === c ? "" : c)}
                style={{ background: c }}
                className={`size-6 rounded-full border border-gray-400 pointer-coarse:size-9 ${color === c ? "ring-2 ring-brand" : ""}`}
              />
            ))}
          </span>
        </div>
      )}

      {pinned.length > 0 && (
        <section aria-label={w.pinned} className="mb-5">
          <h2 className="mb-2 text-sm font-semibold text-muted">{w.pinned}</h2>
          {mosaic(pinned)}
        </section>
      )}
      {others.length > 0 && (
        <section aria-label={w.others}>
          {pinned.length > 0 && <h2 className="mb-2 text-sm font-semibold text-muted">{w.others}</h2>}
          {mosaic(others)}
        </section>
      )}
      {!list.length && (
        <p className="py-16 text-center text-muted">
          {notes.length ? w.nothing : { notes: w.empty, away: w.emptyAway, reminders: w.emptyReminders }[box]}
        </p>
      )}

      {undo && (
        <div
          role="status"
          className="fixed bottom-20 left-1/2 z-40 flex -translate-x-1/2 items-center gap-3 rounded-md bg-gray-900 px-4 py-2 text-sm text-white shadow-lg md:bottom-6"
        >
          {w.saved}
          <button
            type="button"
            className="font-semibold underline"
            onClick={() => {
              void keep(undo, { away: false, ...(undo.pinned ? { pinned: true } : {}) });
              setUndo(null);
            }}
          >
            {w.undo}
          </button>
        </div>
      )}
      {ask?.do === "share" && (
        <ShareDialog
          target="doc"
          id={ask.note.id}
          entity={entity}
          name={ask.note.name}
          links
          maxDays={30}
          onClose={() => {
            setAsk(null);
            void act(async () => undefined);
          }}
        />
      )}
      {ask?.do === "tags" && (
        <Dialog title={w.labels} closeLabel={w.close} onClose={() => setAsk(null)}>
          <TagsField
            label={w.labels}
            value={(notes.find((n) => n.id === ask.note.id) ?? ask.note).tags}
            onChange={(tags) => void act(() => call("PATCH", `doc/${ask.note.id}`, { tags }))}
          />
        </Dialog>
      )}
      {ask?.do === "remind" && (
        <RemindDialog
          note={ask.note}
          w={w}
          onClose={() => setAsk(null)}
          onSave={async (body) => {
            if (await keep(ask.note, body)) setAsk(null);
          }}
        />
      )}
      {ask?.do === "labels" && (
        <Dialog title={w.editLabels} closeLabel={w.close} onClose={() => setAsk(null)}>
          <ul className="grid gap-2">
            {labels.map((t) => (
              <li key={t}>
                <form
                  className="flex gap-2"
                  onSubmit={(e) => {
                    e.preventDefault();
                    const to = String(new FormData(e.currentTarget).get("name") ?? "").trim();
                    if (to && to !== t)
                      void act(() => call("POST", `labels?entity=${entity}`, { old: t, new: to })).then(() =>
                        setLabel(""),
                      );
                  }}
                >
                  <input name="name" className="input" defaultValue={t} maxLength={40} aria-label={w.labels} />
                  <button className="btn-secondary">{w.rename}</button>
                  <Tool
                    icon={Trash2}
                    label={w.drop}
                    onClick={() =>
                      void act(() => call("POST", `labels?entity=${entity}`, { old: t, new: "" })).then(() =>
                        setLabel(""),
                      )
                    }
                  />
                </form>
              </li>
            ))}
          </ul>
        </Dialog>
      )}
    </div>
  );
}

function Card({
  n,
  w,
  locale,
  word,
  onKeep,
  onColor,
  onDo,
  onAsk,
  onLabel,
}: {
  n: NoteCard;
  w: W;
  locale: string;
  word: boolean;
  onKeep: (body: Record<string, unknown>) => void;
  onColor: (c: string) => void;
  onDo: (action: string, body?: Record<string, unknown>) => void;
  onAsk: (what: "remind" | "tags" | "share") => void;
  onLabel: (t: string) => void;
}) {
  const due = n.remind_at ? new Date(n.remind_at) : null;
  return (
    <li
      className="group relative mb-3 break-inside-avoid rounded-lg border border-line bg-surface hover:shadow-md"
      style={n.color ? { background: n.color, color: "#17202e", colorScheme: "light" } : undefined}
    >
      <Link href={`/office/${n.id}`} className="block p-3 pe-10">
        {n.picture && (
          // eslint-disable-next-line @next/next/no-img-element -- private picture served by a relay
          <img src={n.picture} alt="" className="mb-2 max-h-48 w-full rounded object-cover" loading="lazy" />
        )}
        <span className="block font-semibold break-words">{n.name}</span>
        <span className="mt-1 block text-sm break-words">
          {/* A note without a title is named after its first line: it is not written twice. */}
          {n.lines
            .slice(n.lines[0]?.done === null && n.lines[0].t.slice(0, 80).trim() === n.name ? 1 : 0)
            .map((l, i) => (
              <span
                key={i}
                className={`flex gap-1.5 ${l.done ? "line-through opacity-60" : ""} ${i ? "" : "empty:hidden"}`}
              >
                {l.done !== null && <span aria-hidden>{l.done ? "☑" : "☐"}</span>}
                <span className="min-w-0">{l.t}</span>
              </span>
            ))}
        </span>
      </Link>
      <span className={`absolute end-1.5 top-1.5 ${n.pinned ? "" : REVEAL}`}>
        <Tool
          icon={n.pinned ? PinOff : Pin}
          label={n.pinned ? w.unpin : w.pin}
          active={n.pinned}
          onClick={() => onKeep({ pinned: !n.pinned })}
        />
      </span>
      {(due || n.tags.length > 0 || n.shared) && (
        <div className="flex flex-wrap gap-1 px-3 pb-1 text-xs">
          {due && (
            <button
              type="button"
              onClick={() => onAsk("remind")}
              className="flex items-center gap-1 rounded-full border border-current/30 px-2 py-0.5"
            >
              <BellRing className="size-3" aria-hidden />
              {due.toLocaleString(locale, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
              {n.repeat && ` · ${w[n.repeat as "day"]}`}
            </button>
          )}
          {n.tags.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => onLabel(t)}
              className="rounded-full border border-current/30 px-2 py-0.5"
            >
              {t}
            </button>
          ))}
          {n.shared && <Users className="mt-0.5 size-4" aria-label={w.share} />}
        </div>
      )}
      <div className={`flex items-center px-1.5 pb-1.5 ${REVEAL}`}>
        <Tool icon={Bell} label={w.remind} onClick={() => onAsk("remind")} />
        {n.mine && <Tool icon={Share2} label={w.share} onClick={() => onAsk("share")} />}
        {n.mine && (
          <Menu icon={Palette} label={w.color}>
            {(close) => <Tints value={n.color} w={w} onPick={(c) => (onColor(c), close())} />}
          </Menu>
        )}
        <Tool
          icon={n.away ? ArchiveRestore : Archive}
          label={n.away ? w.takeBack : w.putAway}
          onClick={() => onKeep({ away: !n.away })}
        />
        <span className="ms-auto" />
        <Menu icon={Ellipsis} label={`${w.more} ${n.name}`}>
          {(close) => {
            const then = (fn: () => void) => () => (close(), fn());
            return (
              <>
                {n.mine && (
                  <MenuItem icon={Tag} onClick={then(() => onAsk("tags"))}>
                    {w.labels}
                  </MenuItem>
                )}
                <MenuItem icon={Copy} onClick={then(() => onDo("duplicate"))}>
                  {w.copy}
                </MenuItem>
                {word && (
                  <MenuItem icon={FileText} onClick={then(() => onDo("duplicate", { kind: "word" }))}>
                    {w.toWord}
                  </MenuItem>
                )}
                {n.mine && (
                  <MenuItem icon={Trash2} danger onClick={then(() => onDo("trash"))}>
                    {w.trash}
                  </MenuItem>
                )}
              </>
            );
          }}
        </Menu>
      </div>
    </li>
  );
}
const REVEAL =
  "opacity-0 transition-opacity group-hover:opacity-100 group-focus-within:opacity-100 pointer-coarse:opacity-100";

function Tints({ value, w, onPick }: { value: string; w: W; onPick: (c: string) => void }) {
  return (
    <>
      <div className="grid grid-cols-5 gap-1.5 p-1.5">
        {COLORS.map((c) => (
          <button
            key={c}
            type="button"
            aria-label={c}
            aria-pressed={value === c}
            onClick={() => onPick(c)}
            style={{ background: c }}
            className={`size-9 rounded-full border border-gray-400 ${value === c ? "ring-2 ring-brand" : ""}`}
          />
        ))}
      </div>
      <MenuItem onClick={() => onPick("")}>{w.noColor}</MenuItem>
    </>
  );
}

function RemindDialog({
  note,
  w,
  onSave,
  onClose,
}: {
  note: NoteCard;
  w: W;
  onSave: (body: Record<string, unknown>) => void;
  onClose: () => void;
}) {
  const [when, setWhen] = useState(() => local(note.remind_at ? new Date(note.remind_at) : at(1, 8)));
  const [repeat, setRepeat] = useState(note.repeat);
  const [now] = useState(() => new Date());
  const save = (d: Date) => onSave({ remind_at: d.toISOString(), repeat });
  const quick: [string, Date][] = [
    ...(now.getHours() < 18 ? [[w.today, at(0, 18)] as [string, Date]] : []),
    [w.tomorrow, at(1, 8)],
    [w.nextWeek, at((8 - now.getDay()) % 7 || 7, 8)],
  ];
  return (
    <Dialog title={`${w.remind} · ${note.name}`} closeLabel={w.close} onClose={onClose}>
      <div className="mb-4 flex flex-wrap gap-2">
        {quick.map(([label, d]) => (
          <button key={label} type="button" className="btn-secondary" onClick={() => save(d)}>
            {label}
          </button>
        ))}
      </div>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          save(new Date(when));
        }}
      >
        <label className="grid gap-1 text-sm">
          {w.when}
          <input
            type="datetime-local"
            className="input"
            required
            min={local(now)}
            value={when}
            onChange={(e) => setWhen(e.target.value)}
          />
        </label>
        <label className="grid gap-1 text-sm">
          {w.repeat}
          <select className="input" value={repeat} onChange={(e) => setRepeat(e.target.value)}>
            <option value="">{w.never}</option>
            {(["day", "week", "month", "year"] as const).map((r) => (
              <option key={r} value={r}>
                {w[r]}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-2">
          <button className="btn-primary">{w.save}</button>
          {note.remind_at && (
            <button type="button" className="btn-secondary" onClick={() => onSave({ remind_at: null })}>
              {w.dropReminder}
            </button>
          )}
        </div>
      </form>
    </Dialog>
  );
}

type Body = { name: string; content: { type: "doc"; content: unknown[] }; tags: string[]; color: string };
const line = (t: string) => ({ type: "paragraph", ...(t ? { content: [{ type: "text", text: t }] } : {}) });
/** The picture comes first, as on the card. */
async function addPicture(id: number, content: Body["content"], src: string) {
  await call("POST", `doc/${id}/do/fill`, {
    content: { type: "doc", content: [{ type: "image", attrs: { src } }, ...content.content] },
  });
}

/** A note in two gestures: write, save. The first words give the title when it is left empty. */
function QuickNote({
  w,
  label,
  onSave,
}: {
  w: W;
  label: string;
  onSave: (body: Body, picture: File | null, pin: boolean) => Promise<boolean>;
}) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [items, setItems] = useState<string[] | null>(null);
  const [color, setColor] = useState("");
  const [pin, setPin] = useState(false);
  const [picture, setPicture] = useState<File | null>(null);
  const [draw, setDraw] = useState(false);
  const [busy, setBusy] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const body = items ? items.filter((t) => t.trim()).join("\n") : text.trim();
  const reset = () => {
    setOpen(false);
    setTitle("");
    setText("");
    setItems(null);
    setColor("");
    setPin(false);
    setPicture(null);
  };
  async function save() {
    if (!body && !title.trim() && !picture) return reset();
    setBusy(true);
    const lines = body ? body.split("\n") : [];
    const content = items
      ? [
          {
            type: "taskList",
            content: lines.map((t) => ({ type: "taskItem", attrs: { checked: false }, content: [line(t)] })),
          },
        ]
      : lines.map(line);
    const ok = await onSave(
      {
        name: title.trim() || lines[0]?.slice(0, 80) || picture?.name.replace(/\.\w+$/, "") || "",
        content: { type: "doc", content: content.length && lines.length ? content : [line("")] },
        tags: [...new Set([...labelsOf(`${title}\n${body}`), ...(label ? [label] : [])])],
        color,
      },
      picture,
      pin,
    );
    setBusy(false);
    if (ok) reset();
  }
  if (!open)
    return (
      <div className="mx-auto mb-6 flex max-w-xl items-center rounded-lg border border-line bg-surface shadow-sm">
        <button type="button" className="flex-1 px-4 py-3 text-start text-muted" onClick={() => setOpen(true)}>
          {w.write}
        </button>
        <Tool icon={CheckSquare} label={w.checklist} onClick={() => (setOpen(true), setItems([""]))} />
        <Tool icon={Pencil} label={w.drawing} onClick={() => (setOpen(true), setDraw(true))} />
        <span className="w-2" />
      </div>
    );
  return (
    <form
      className="mx-auto mb-6 grid max-w-xl gap-2 rounded-lg border border-line bg-surface p-3 shadow-md"
      style={color ? { background: color, color: "#17202e", colorScheme: "light" } : undefined}
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) void save();
      }}
    >
      <div className="flex items-center gap-1">
        <input
          className="min-w-0 flex-1 bg-transparent px-1 text-base font-semibold outline-none"
          aria-label={w.title}
          placeholder={w.title}
          maxLength={190}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <Tool icon={pin ? PinOff : Pin} label={pin ? w.unpin : w.pin} active={pin} onClick={() => setPin(!pin)} />
      </div>
      {picture && (
        <p className="flex items-center gap-1 text-sm">
          <ImagePlus className="size-4" aria-hidden />
          <span className="truncate">{picture.name}</span>
          <Tool icon={X} label={w.drop} onClick={() => setPicture(null)} />
        </p>
      )}
      {items ? (
        <ul>
          {items.map((t, i) => (
            <li key={i} className="flex items-center gap-2 px-1">
              <span aria-hidden>☐</span>
              <input
                className="min-w-0 flex-1 bg-transparent py-1.5 outline-none"
                aria-label={`${w.item} ${i + 1}`}
                placeholder={w.item}
                autoFocus={i === items.length - 1}
                value={t}
                onChange={(e) => setItems(items.map((x, k) => (k === i ? e.target.value : x)))}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.ctrlKey && !e.metaKey) {
                    e.preventDefault();
                    if (t.trim()) setItems([...items.slice(0, i + 1), "", ...items.slice(i + 1)]);
                  } else if (e.key === "Backspace" && !t && items.length > 1) {
                    e.preventDefault();
                    setItems(items.filter((_, k) => k !== i));
                  }
                }}
              />
            </li>
          ))}
        </ul>
      ) : (
        <textarea
          className="min-h-24 resize-y bg-transparent px-1 outline-none"
          aria-label={w.write}
          placeholder={w.write}
          autoFocus
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      )}
      <div className="flex items-center gap-0.5">
        <Tool
          icon={CheckSquare}
          label={w.checklist}
          active={!!items}
          onClick={() => {
            if (items) setText(items.join("\n").trim());
            setItems(items ? null : text.trim() ? text.trim().split("\n") : [""]);
          }}
        />
        <Tool icon={ImagePlus} label={w.image} onClick={() => file.current?.click()} />
        <input
          ref={file}
          type="file"
          hidden
          accept="image/png,image/jpeg,image/gif,image/webp"
          onChange={(e) => {
            setPicture(e.target.files?.[0] ?? picture);
            e.target.value = "";
          }}
        />
        <Tool icon={Pencil} label={w.drawing} onClick={() => setDraw(true)} />
        <Menu icon={Palette} label={w.color}>
          {(close) => <Tints value={color} w={w} onPick={(c) => (setColor(c), close())} />}
        </Menu>
        <button type="button" className="btn-secondary ms-auto" onClick={reset}>
          {w.close}
        </button>
        <button className="btn-primary" disabled={busy}>
          <Plus className="size-4" aria-hidden />
          {w.save}
        </button>
      </div>
      {draw && <DrawDialog onDone={setPicture} onClose={() => setDraw(false)} />}
    </form>
  );
}
