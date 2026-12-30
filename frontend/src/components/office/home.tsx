"use client";

import {
  Archive,
  ArrowUpFromLine,
  Clock,
  Copy,
  Download,
  Ellipsis,
  Folder,
  FolderInput,
  Grid2x2,
  LayoutGrid,
  LayoutList,
  Lightbulb,
  List,
  Palette,
  Pencil,
  Plus,
  RotateCcw,
  Search,
  Share2,
  Star,
  Trash2,
  UserRoundX,
  Users,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { useT } from "@/i18n/client";

import { call, OfficeError, saveFile } from "./api";
import { ArchiveDialog } from "./archive-dialog";
import { Dialog } from "./dialog";
import { DISPLAYS, type Display } from "./display";
import { KIND } from "./kinds";
import { HandOver } from "./hand-over";
import { ShareDialog } from "./share-dialog";
import { TagsField } from "./tags-field";
import { dateText, fill, sizeText, wordsOf, type Words } from "./text";
import { Colors, Menu, MenuItem } from "./toolbar";
import type { DocCard, FolderCard, Home, Kind } from "./types";

type View = "notes" | "files" | "shared" | "recent" | "starred" | "trash";
const VIEWS: { id: View; icon: LucideIcon }[] = [
  { id: "files", icon: Folder },
  { id: "notes", icon: Lightbulb },
  { id: "recent", icon: Clock },
  { id: "starred", icon: Star },
  { id: "shared", icon: Users },
  { id: "trash", icon: Trash2 },
];
const LOOK: Record<Display, { icon: LucideIcon; label: "mosaicThumbs" | "mosaicPlain" | "listThumbs" | "listPlain" }> =
  {
    "mosaic-thumbs": { icon: LayoutGrid, label: "mosaicThumbs" },
    mosaic: { icon: Grid2x2, label: "mosaicPlain" },
    "list-thumbs": { icon: LayoutList, label: "listThumbs" },
    list: { icon: List, label: "listPlain" },
  };
type Ask =
  | { do: "folder" }
  | { do: "rename"; doc?: DocCard; folder?: FolderCard }
  | { do: "move"; doc?: DocCard; folder?: FolderCard }
  | { do: "tags"; doc: DocCard }
  | { do: "share"; doc?: DocCard; folder?: FolderCard }
  | { do: "new"; kind: Kind }
  | { do: "archive"; doc?: DocCard; folder?: FolderCard }
  | { do: "handover" };

/** The person's office: folders, recent, favourites, shared, trash, search, import by drag and drop. */
export function OfficeHome({ initial, entity, display: kept }: { initial: Home; entity: number; display: Display }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const router = useRouter();
  const [home, setHome] = useState(initial);
  const [shownInitial, setShownInitial] = useState(initial);
  const [q, setQ] = useState("");
  const [display, setDisplay] = useState(kept);
  const cards = display.startsWith("mosaic");
  const thumbs = display.endsWith("thumbs");
  const [ask, setAsk] = useState<Ask | null>(null);
  const [error, setError] = useState("");
  const [sending, setSending] = useState<string[]>([]);
  const [over, setOver] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  if (initial !== shownInitial) {
    // Another view or folder came from the server.
    setShownInitial(initial);
    setHome(initial);
    setQ("");
  }
  const view = initial.view as View;
  const folder = initial.folder;

  const load = useCallback(
    async (search: string) => {
      const p = new URLSearchParams({ entity: String(entity) });
      if (search) p.set("q", search);
      else {
        p.set("view", view);
        if (folder) p.set("folder", String(folder.id));
      }
      setHome(await call<Home>("GET", `home?${p}`));
    },
    [entity, view, folder],
  );
  const fail = useCallback(
    (e: unknown) => setError(e instanceof OfficeError ? e.message || w.network : w.error),
    [w.error, w.network],
  );
  const act = async (fn: () => Promise<unknown>): Promise<boolean> => {
    setError("");
    try {
      await fn();
      await load(q);
      return true;
    } catch (e) {
      fail(e);
      return false;
    }
  };
  const typed = useRef(false);
  useEffect(() => {
    if (!typed.current) return;
    const timer = setTimeout(() => load(q.trim()).catch(fail), 250);
    return () => clearTimeout(timer);
  }, [q, load, fail]);

  async function send(files: FileList | File[]) {
    for (const f of files) {
      setSending((s) => [...s, f.name]);
      const form = new FormData();
      form.append("file", f);
      if (folder) form.append("folder", String(folder.id));
      await act(() =>
        f.size > home.max_file
          ? Promise.reject(new OfficeError(`${f.name} : ${sizeText(home.max_file, locale)} max.`, 422))
          : call("POST", `upload?entity=${entity}`, form),
      );
      setSending((s) => s.slice(1));
    }
  }
  const create = (body: Record<string, unknown>) =>
    act(async () => {
      const d = await call<DocCard>("POST", `new?entity=${entity}`, { folder_id: folder?.id ?? null, ...body });
      router.push(`/office/${d.id}`);
    });
  const label = (k: { label: string; label_en: string }) => (locale === "en" ? k.label_en : k.label);
  const canAdd = home.can_add && view !== "trash" && view !== "shared";
  const archives = home.extras.includes("archive");
  const empty = !home.documents.length && !home.folders.length;

  const docMenu = (d: DocCard) => (
    <Menu icon={Ellipsis} label={`${w.more} ${d.name}`}>
      {(close) => {
        const then = (fn: () => void) => () => {
          close();
          fn();
        };
        const act2 = (path: string, body?: unknown) =>
          then(() => void act(() => call("POST", `doc/${d.id}/do/${path}`, body)));
        if (d.trashed_at)
          return (
            <>
              <MenuItem icon={RotateCcw} onClick={act2("take-out")}>
                {w.restore}
              </MenuItem>
              <MenuItem
                icon={Trash2}
                danger
                onClick={then(() => {
                  if (window.confirm(fill(w.purgeAsk, { n: d.name }))) void act(() => call("DELETE", `doc/${d.id}`));
                })}
              >
                {w.purge}
              </MenuItem>
            </>
          );
        return (
          <>
            <MenuItem icon={Star} onClick={act2("star", { starred: !d.starred })}>
              {d.starred ? w.unstar : w.star}
            </MenuItem>
            {d.mine && (
              <>
                <MenuItem icon={Share2} onClick={then(() => setAsk({ do: "share", doc: d }))}>
                  {w.share}
                </MenuItem>
                <MenuItem icon={Pencil} onClick={then(() => setAsk({ do: "rename", doc: d }))}>
                  {w.rename}
                </MenuItem>
                <MenuItem icon={FolderInput} onClick={then(() => setAsk({ do: "move", doc: d }))}>
                  {w.move}
                </MenuItem>
                <MenuItem icon={Palette} onClick={then(() => setAsk({ do: "tags", doc: d }))}>
                  {w.tags}, {w.color.toLowerCase()}
                </MenuItem>
              </>
            )}
            <MenuItem icon={Copy} onClick={act2("duplicate")}>
              {w.duplicate}
            </MenuItem>
            {archives && (
              <MenuItem icon={Archive} onClick={then(() => setAsk({ do: "archive", doc: d }))}>
                {w.archiveMore}
              </MenuItem>
            )}
            {d.extras.archive?.href && (
              <MenuItem icon={Archive} onClick={then(() => router.push(d.extras.archive!.href))}>
                {w.seeArchive}
              </MenuItem>
            )}
            {d.filename && (
              <MenuItem icon={Download} onClick={then(() => saveFile(`/office/files/${d.id}/original`))}>
                {w.original}
              </MenuItem>
            )}
            {d.mine && (
              <MenuItem icon={Trash2} danger onClick={act2("trash")}>
                {w.toTrash}
              </MenuItem>
            )}
          </>
        );
      }}
    </Menu>
  );
  const folderMenu = (f: FolderCard) =>
    f.mine && (
      <Menu icon={Ellipsis} label={`${w.more} ${f.name}`}>
        {(close) => {
          const then = (fn: () => void) => () => {
            close();
            fn();
          };
          return (
            <>
              <MenuItem icon={Share2} onClick={then(() => setAsk({ do: "share", folder: f }))}>
                {w.share}
              </MenuItem>
              <MenuItem icon={Pencil} onClick={then(() => setAsk({ do: "rename", folder: f }))}>
                {w.rename}
              </MenuItem>
              <MenuItem icon={FolderInput} onClick={then(() => setAsk({ do: "move", folder: f }))}>
                {w.move}
              </MenuItem>
              {archives && (
                <MenuItem icon={Archive} onClick={then(() => setAsk({ do: "archive", folder: f }))}>
                  {w.archiveMore}
                </MenuItem>
              )}
              <MenuItem
                icon={Trash2}
                danger
                onClick={then(() => {
                  if (window.confirm(fill(w.removeFolderAsk, { n: f.name })))
                    void act(() => call("DELETE", `folder/${f.id}`));
                })}
              >
                {w.toTrash}
              </MenuItem>
            </>
          );
        }}
      </Menu>
    );
  const who = (d: DocCard) => (d.mine ? w.me : d.owner.name);

  return (
    <div
      className="relative flex min-h-[calc(100dvh-46px)] flex-col"
      onDragOver={(e) => {
        if (!canAdd || !e.dataTransfer.types.includes("Files")) return;
        e.preventDefault();
        setOver(true);
      }}
      onDragLeave={(e) => e.currentTarget === e.target && setOver(false)}
      onDrop={(e) => {
        if (!over) return;
        e.preventDefault();
        setOver(false);
        void send(e.dataTransfer.files);
      }}
    >
      <nav
        aria-label={w.office}
        className="flex shrink-0 gap-1 overflow-x-auto border-b border-line bg-surface p-2 md:hidden"
      >
        {VIEWS.map(({ id, icon: Icon }) => {
          const on = view === id && !(folder && !folder.mine && id === "files");
          return (
            <Link
              key={id}
              href={id === "files" ? "/office" : `/office?view=${id}`}
              aria-current={on ? "page" : undefined}
              className={`flex shrink-0 items-center gap-2 rounded-md px-3 py-1.5 whitespace-nowrap hover:bg-gray-100 dark:hover:bg-gray-800 pointer-coarse:py-2.5 ${on ? "bg-brand-subtle font-medium text-brand" : ""}`}
            >
              <Icon className="size-4" aria-hidden />
              {w[id]}
            </Link>
          );
        })}
      </nav>

      <div className="min-w-0 flex-1 p-3 md:p-5">
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <h1 className="me-auto flex min-w-0 flex-wrap items-center gap-1 text-lg font-semibold">
            {folder ? (
              <>
                <Link href={folder.mine ? "/office" : "/office?view=shared"} className="text-brand hover:underline">
                  {folder.mine ? w.files : w.shared}
                </Link>
                {initial.trail.map((f, i) => (
                  <span key={f.id} className="flex items-center gap-1">
                    <span className="text-muted" aria-hidden>
                      /
                    </span>
                    {i < initial.trail.length - 1 ? (
                      <Link href={`/office?folder=${f.id}`} className="text-brand hover:underline">
                        {f.name}
                      </Link>
                    ) : (
                      f.name
                    )}
                  </span>
                ))}
              </>
            ) : (
              w[view]
            )}
          </h1>
          <div className="relative w-full sm:w-64">
            <Search className="absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
            <input
              type="search"
              className="input ps-8"
              aria-label={w.search}
              placeholder={w.search}
              value={q}
              onChange={(e) => {
                typed.current = true;
                setQ(e.target.value);
              }}
            />
          </div>
          <Menu icon={LOOK[display].icon} label={w.display} text={<span className="max-sm:sr-only">{w.display}</span>}>
            {(close) =>
              DISPLAYS.map((d) => (
                <MenuItem
                  key={d}
                  icon={LOOK[d].icon}
                  active={d === display}
                  onClick={() => {
                    close();
                    setDisplay(d);
                    document.cookie = `omni_office_display=${d}; path=/; max-age=31536000; samesite=lax`;
                  }}
                >
                  {w[LOOK[d].label]}
                </MenuItem>
              ))
            }
          </Menu>
          {home.can_transfer && (
            <button
              type="button"
              className="btn-secondary"
              aria-label={w.handOver}
              title={w.handOver}
              onClick={() => setAsk({ do: "handover" })}
            >
              <UserRoundX className="size-4" aria-hidden />
            </button>
          )}
          {canAdd && (
            <>
              <button type="button" className="btn-secondary" onClick={() => file.current?.click()}>
                <ArrowUpFromLine className="size-4" aria-hidden />
                <span className="max-lg:sr-only">{w.upload}</span>
              </button>
              <input
                ref={file}
                type="file"
                multiple
                hidden
                onChange={(e) => {
                  if (e.target.files) void send([...e.target.files]);
                  e.target.value = "";
                }}
              />
            </>
          )}
        </div>

        {error && (
          <p role="alert" className="mb-3 rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">
            {error}
          </p>
        )}
        {sending.length > 0 && (
          <p role="status" className="mb-3 rounded-md bg-brand-subtle px-3 py-2 text-sm">
            {w.uploading} {sending[0]} {sending.length > 1 && `(+${sending.length - 1})`}
          </p>
        )}
        {view === "trash" && !q && (
          <p className="mb-3 text-sm text-muted">{fill(w.trashNote, { n: home.trash_days })}</p>
        )}

        {canAdd && !q && (
          <div className="mb-5 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
            <button type="button" title={w.newFolder} onClick={() => setAsk({ do: "folder" })} className={CREATE}>
              <Folder className="size-5 text-muted" aria-hidden />
              {w.folder}
              <Plus className="size-4 text-muted" aria-label={w.new} />
            </button>
            {home.kinds.map((k) => {
              const { icon: Icon, color } = KIND[k.code];
              return (
                <button
                  key={k.code}
                  type="button"
                  onClick={() =>
                    home.templates.some((t) => t.kind === k.code)
                      ? setAsk({ do: "new", kind: k.code })
                      : void create({ kind: k.code })
                  }
                  className={CREATE}
                >
                  <Icon className={`size-5 ${color}`} aria-hidden />
                  {label(k)}
                  <Plus className="size-4 text-muted" aria-label={w.new} />
                </button>
              );
            })}
            {!home.kinds.length && (
              <p className="text-sm text-muted">
                {w.noEditor}{" "}
                <Link href="/marketplace" className="text-brand underline">
                  {w.marketplace}
                </Link>
              </p>
            )}
          </div>
        )}

        {empty ? (
          <div className="py-16 text-center">
            <p className="font-medium">
              {view === "shared" && !q ? w.emptyShared : view === "trash" && !q ? w.emptyTrash : w.empty}
            </p>
            {canAdd && !q && <p className="mt-1 text-sm text-muted">{w.emptyHint}</p>}
          </div>
        ) : cards ? (
          <>
            {home.folders.length > 0 && (
              <ul className={`${TILES} mb-3`}>
                {home.folders.map((f) => (
                  <li key={`f${f.id}`} className="card flex items-center gap-2 p-3">
                    <Folder className="size-5 shrink-0" style={{ color: f.color || undefined }} aria-hidden />
                    <Link
                      href={`/office?folder=${f.id}`}
                      className="min-w-0 flex-1 truncate font-medium hover:underline"
                    >
                      {f.name}
                    </Link>
                    {folderMenu(f)}
                  </li>
                ))}
              </ul>
            )}
            <ul className={TILES}>
              {home.documents.map((d) => {
                const { icon: Icon, color } = KIND[d.kind] ?? KIND.file;
                if (!thumbs)
                  return (
                    <li key={d.id} className="card flex items-center gap-2 p-3">
                      <Icon className={`size-5 shrink-0 ${color}`} aria-hidden />
                      <Link href={`/office/${d.id}`} title={d.name} className="min-w-0 flex-1 hover:underline">
                        <span className="block truncate font-medium">{d.name}</span>
                        <span className="block truncate text-xs text-muted">{dateText(d.edited_at, locale)}</span>
                      </Link>
                      <Filed d={d} w={w} locale={locale} />
                      {d.starred && (
                        <Star className="size-3.5 shrink-0 fill-current text-amber-500" aria-label={w.starred} />
                      )}
                      {docMenu(d)}
                    </li>
                  );
                return (
                  <li key={d.id} className="card flex flex-col overflow-hidden">
                    <Link
                      href={`/office/${d.id}`}
                      aria-label={d.name}
                      style={{ background: d.color || undefined }}
                      className="block h-36 overflow-hidden border-b border-line bg-canvas px-3 pt-3"
                    >
                      <Thumb key={d.edited_at} d={d} />
                    </Link>
                    <div className="flex items-center gap-2 p-2">
                      <Icon className={`size-4 shrink-0 ${color}`} aria-hidden />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-medium">{d.name}</span>
                        <span className="block truncate text-xs text-muted">{dateText(d.edited_at, locale)}</span>
                      </span>
                      <Filed d={d} w={w} locale={locale} />
                      {d.starred && <Star className="size-3.5 fill-current text-amber-500" aria-label={w.starred} />}
                      {docMenu(d)}
                    </div>
                  </li>
                );
              })}
            </ul>
          </>
        ) : (
          <div className="card overflow-hidden">
            <div
              className="grid grid-cols-[1fr_auto] gap-3 border-b border-line px-3 py-2 text-sm font-semibold text-muted md:grid-cols-[1fr_10rem_9rem_5rem_2rem]"
              aria-hidden
            >
              <span>{w.name}</span>
              <span className="max-md:hidden">{w.owner}</span>
              <span className="max-md:hidden">{w.edited}</span>
              <span className="text-end max-md:hidden">{w.size}</span>
            </div>
            <ul>
              {home.folders.map((f) => (
                <li key={`f${f.id}`} className={ROW}>
                  <Link href={`/office?folder=${f.id}`} className="flex min-w-0 items-center gap-2 font-medium">
                    <Folder className="size-5 shrink-0" style={{ color: f.color || undefined }} aria-hidden />
                    <span className="truncate hover:underline">{f.name}</span>
                  </Link>
                  <span className="truncate text-muted max-md:hidden">{f.mine ? w.me : f.owner.name}</span>
                  <span className="max-md:hidden" />
                  <span className="max-md:hidden" />
                  <span className="flex justify-end">{folderMenu(f)}</span>
                </li>
              ))}
              {home.documents.map((d) => {
                const { icon: Icon, color } = KIND[d.kind] ?? KIND.file;
                return (
                  <li key={d.id} className={ROW}>
                    <Link href={`/office/${d.id}`} className="flex min-w-0 items-center gap-2">
                      {thumbs ? (
                        <span className="h-12 w-16 shrink-0 overflow-hidden rounded border border-line bg-canvas">
                          <Thumb key={d.edited_at} d={d} small />
                        </span>
                      ) : (
                        <Icon className={`size-5 shrink-0 ${color}`} aria-hidden />
                      )}
                      <span className="min-w-0">
                        <span className="flex items-center gap-1.5">
                          <span className="truncate font-medium hover:underline">{d.name}</span>
                          {d.starred && (
                            <Star className="size-3.5 shrink-0 fill-current text-amber-500" aria-label={w.starred} />
                          )}
                          <Filed d={d} w={w} locale={locale} />
                          {d.shared && <Users className="size-3.5 shrink-0 text-muted" aria-label={w.share} />}
                        </span>
                        {(d.tags.length > 0 || q) && (
                          <span className="block truncate text-xs text-muted">
                            {d.tags.map((t) => `#${t}`).join(" ")} {q && d.excerpt}
                          </span>
                        )}
                        <span className="block text-xs text-muted md:hidden">{dateText(d.edited_at, locale)}</span>
                      </span>
                    </Link>
                    <span className="truncate text-muted max-md:hidden">{who(d)}</span>
                    <span className="text-muted max-md:hidden">{dateText(d.edited_at, locale)}</span>
                    <span className="text-end tabular-nums text-muted max-md:hidden">
                      {d.size ? sizeText(d.size, locale) : ""}
                    </span>
                    <span className="flex justify-end">{docMenu(d)}</span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}
        <div className="mt-6 max-w-56">
          <div
            role="meter"
            aria-label={w.size}
            aria-valuemin={0}
            aria-valuemax={home.quota}
            aria-valuenow={home.used}
            className="h-1.5 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-800"
          >
            <div
              className={`h-full ${home.used > home.quota * 0.9 ? "bg-danger" : "bg-brand"}`}
              style={{ width: `${Math.min(100, (home.used / home.quota) * 100)}%` }}
            />
          </div>
          <p className="mt-1.5 text-xs text-muted">
            {fill(w.used, { a: sizeText(home.used, locale), b: sizeText(home.quota, locale) })}
          </p>
        </div>
      </div>

      {over && (
        <div className="pointer-events-none absolute inset-2 z-20 grid place-items-center rounded-lg border-2 border-dashed border-brand bg-brand-subtle/90 text-lg font-semibold text-brand">
          {w.dropHere}
        </div>
      )}
      {ask?.do === "handover" ? (
        <HandOver
          entity={entity}
          w={w}
          onClose={() => {
            setAsk(null);
            void load(q).catch(fail);
          }}
        />
      ) : ask?.do === "archive" ? (
        <ArchiveDialog
          target={ask.doc ? { doc: ask.doc.id } : { folder: ask.folder!.id }}
          entity={entity}
          onFiled={() => void load(q).catch(fail)}
          onClose={() => setAsk(null)}
        />
      ) : ask?.do === "share" ? (
        <ShareDialog
          target={ask.doc ? "doc" : "folder"}
          id={(ask.doc ?? ask.folder)!.id}
          entity={entity}
          name={(ask.doc ?? ask.folder)!.name}
          links={!!ask.doc && home.can_link}
          maxDays={30}
          onClose={() => {
            setAsk(null);
            void load(q).catch(fail);
          }}
        />
      ) : ask ? (
        <AskDialog
          ask={ask}
          w={w}
          home={home}
          entity={entity}
          onClose={() => setAsk(null)}
          onCreate={(body) => {
            setAsk(null);
            void create(body);
          }}
          onSave={async (method, path, body) => {
            if (await act(() => call(method, path, body))) setAsk(null);
          }}
        />
      ) : null}
    </div>
  );
}

const TILES = "grid grid-cols-[repeat(auto-fill,minmax(11rem,1fr))] gap-3";
const CREATE =
  "flex items-center gap-2 rounded-md border border-line bg-surface px-3 py-2 text-start font-medium hover:border-brand pointer-coarse:py-3";
/** First page of the document, or its icon while there is none. */
function Thumb({ d, small }: { d: DocCard; small?: boolean }) {
  const [failed, setFailed] = useState(false);
  const { icon: Icon, color } = KIND[d.kind] ?? KIND.file;
  if (failed)
    return (
      <span className="grid size-full place-items-center">
        <Icon className={`${small ? "size-5" : "size-10"} ${color}`} aria-hidden strokeWidth={small ? 2 : 1.25} />
      </span>
    );
  return (
    // eslint-disable-next-line @next/next/no-img-element -- private picture served by a relay
    <img
      src={`/office/files/${d.id}/thumb?v=${encodeURIComponent(d.edited_at ?? "")}`}
      alt=""
      loading="lazy"
      decoding="async"
      onError={() => setFailed(true)}
      className="w-full"
    />
  );
}

function Filed({ d, w, locale }: { d: DocCard; w: Words; locale: string }) {
  if (!d.extras.archive) return null;
  return (
    <span title={fill(w.archivedOn, { n: dateText(d.extras.archive.at, locale) })} className="shrink-0">
      <Archive className="size-3.5 text-green-700 dark:text-green-400" aria-label={w.archived} />
    </span>
  );
}

const ROW =
  "grid grid-cols-[1fr_auto] items-center gap-3 border-b border-line px-3 py-2 last:border-b-0 hover:bg-gray-50 dark:hover:bg-gray-900 md:grid-cols-[1fr_10rem_9rem_5rem_2rem]";

function AskDialog({
  ask,
  w,
  home,
  entity,
  onClose,
  onCreate,
  onSave,
}: {
  ask: Exclude<Ask, { do: "share" | "archive" }>;
  w: Words;
  home: Home;
  entity: number;
  onClose: () => void;
  onCreate: (body: Record<string, unknown>) => void;
  onSave: (method: string, path: string, body: unknown) => Promise<void>;
}) {
  const target = "folder" in ask || "doc" in ask ? (ask.doc ?? ("folder" in ask ? ask.folder : undefined)) : undefined;
  const isDoc = "doc" in ask && !!ask.doc;
  const [name, setName] = useState(ask.do === "rename" ? (target?.name ?? "") : "");
  const [folders, setFolders] = useState<FolderCard[] | null>(null);
  useEffect(() => {
    if (ask.do === "move")
      call<{ folders: FolderCard[] }>("GET", `tree?entity=${entity}`)
        .then((r) => setFolders(r.folders))
        .catch(() => setFolders([]));
  }, [ask.do, entity]);
  const path = target ? `${isDoc ? "doc" : "folder"}/${target.id}` : `folder?entity=${entity}`;

  if (ask.do === "new")
    return (
      <Dialog title={w.new} closeLabel={w.close} onClose={onClose}>
        <button type="button" className="btn-primary" onClick={() => onCreate({ kind: ask.kind })}>
          <Plus className="size-4" aria-hidden />
          {w.blank}
        </button>
        <h3 className="mt-4 mb-2 text-sm font-semibold">{w.templates}</h3>
        <ul className="grid gap-2 sm:grid-cols-2">
          {home.templates
            .filter((t) => t.kind === ask.kind)
            .map((t) => (
              <li key={t.id}>
                <button
                  type="button"
                  onClick={() => onCreate({ template_id: t.id })}
                  className="h-full w-full rounded-md border border-line p-3 text-start hover:border-brand"
                >
                  <span className="block font-medium">{t.name}</span>
                  <span className="text-sm text-muted">{t.description}</span>
                </button>
              </li>
            ))}
        </ul>
      </Dialog>
    );
  if (ask.do === "tags")
    return (
      <Dialog title={ask.doc.name} closeLabel={w.close} onClose={onClose}>
        <TagsField label={w.tags} value={ask.doc.tags} onChange={(tags) => void onSave("PATCH", path, { tags })} />
        <p className="mt-4 text-sm font-semibold">{w.color}</p>
        <Colors value={ask.doc.color} none={w.cancel} onPick={(c) => void onSave("PATCH", path, { color: c ?? "" })} />
      </Dialog>
    );
  if (ask.do === "move") {
    const tree = (parent: number | null, depth: number): React.ReactNode =>
      folders
        ?.filter((f) => f.parent_id === parent && (isDoc || f.id !== target?.id))
        .map((f) => (
          <li key={f.id}>
            <Place name={f.name} depth={depth} onClick={() => void onSave("PATCH", path, { [key]: f.id })} />
            <ul>{tree(f.id, depth + 1)}</ul>
          </li>
        ));
    const key = isDoc ? "folder_id" : "parent_id";
    return (
      <Dialog title={w.moveTo} closeLabel={w.close} onClose={onClose}>
        <ul>
          <li>
            <Place name={w.root} depth={0} onClick={() => void onSave("PATCH", path, { [key]: null })} />
          </li>
          {tree(null, 1)}
        </ul>
      </Dialog>
    );
  }
  return (
    <Dialog title={ask.do === "folder" ? w.newFolder : w.rename} closeLabel={w.close} onClose={onClose}>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          void onSave(
            ask.do === "folder" ? "POST" : "PATCH",
            path,
            ask.do === "folder" ? { name, parent_id: home.folder?.id ?? null } : { name },
          );
        }}
      >
        <input
          className="input"
          autoFocus
          required
          maxLength={190}
          aria-label={ask.do === "folder" ? w.folderName : w.name}
          placeholder={ask.do === "folder" ? w.folderName : w.name}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <button className="btn-primary">{w.ok}</button>
      </form>
    </Dialog>
  );
}

function Place({ name, depth, onClick }: { name: string; depth: number; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      style={{ paddingInlineStart: `${0.5 + depth}rem` }}
      className="flex w-full items-center gap-2 rounded-md py-2 pe-2 text-start hover:bg-gray-100 dark:hover:bg-gray-800"
    >
      <Folder className="size-4 text-muted" aria-hidden />
      {name}
    </button>
  );
}
