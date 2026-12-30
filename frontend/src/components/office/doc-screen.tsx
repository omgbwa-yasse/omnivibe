"use client";

import {
  Archive,
  ArrowLeft,
  Copy,
  Download,
  Ellipsis,
  History,
  MessageSquare,
  Printer,
  Share2,
  Sparkles,
  Star,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { useT } from "@/i18n/client";

import { call, OfficeError, saveFile } from "./api";
import { ArchiveDialog } from "./archive-dialog";
import { Assistant } from "./assistant";
import { CommentsPanel } from "./comments-panel";
import { codecOf, KIND } from "./kinds";
import { Live } from "./live";
import { Avatar, ShareDialog } from "./share-dialog";
import { dateText, fill, sizeText, wordsOf } from "./text";
import { TagsField } from "./tags-field";
import { Menu, MenuItem, Tool } from "./toolbar";
import type { Comment, DocCard, DocInfo, EditorHandle, Person, Selection } from "./types";
import { VersionsPanel } from "./versions-panel";

const RichEditor = dynamic(() => import("./rich-editor").then((m) => m.RichEditor), { ssr: false });
const SheetEditor = dynamic(() => import("./sheet/sheet-editor").then((m) => m.SheetEditor), { ssr: false });
const SlidesEditor = dynamic(() => import("./slides/slides-editor").then((m) => m.SlidesEditor), { ssr: false });

type Handle = EditorHandle & { print(): void };
type Panel = "comments" | "versions" | "assistant" | null;

const EXPORTS: Record<string, string> = {
  pdf: "PDF/A (.pdf)",
  docx: "Word (.docx)",
  xlsx: "Excel (.xlsx)",
  pptx: "PowerPoint (.pptx)",
  csv: "CSV",
  md: "Markdown (.md)",
  txt: "Texte (.txt)",
};

/** One document: its editor (several people at once), comments, versions, assistant and sharing. */
export function DocScreen({ initial, me }: { initial: DocInfo; me: Person }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [info, setInfo] = useState(initial);
  const [turn, setTurn] = useState(0);
  const [gone, setGone] = useState("");

  // The server replaced the content (restored version, new right…): open the document again.
  const reload = useCallback(async () => {
    for (let i = 0; ; i++) {
      try {
        setInfo(await call<DocInfo>("GET", `doc/${initial.id}`));
        setTurn((t) => t + 1);
        return;
      } catch (e) {
        if (e instanceof OfficeError && e.status && e.status < 500) return setGone(e.message || w.error);
        await new Promise((r) => setTimeout(r, Math.min(1000 * 2 ** i, 15000)));
      }
    }
  }, [initial.id, w.error]);

  if (gone)
    return (
      <div className="flex flex-col items-center gap-3 p-16 text-center">
        <p>{gone}</p>
        <Link href="/office" className="btn-primary">
          {w.back}
        </Link>
      </div>
    );
  return <Session key={turn} info={info} me={me} reload={reload} />;
}

function Session({ info, me, reload }: { info: DocInfo; me: Person; reload: () => Promise<void> }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const router = useRouter();
  const [live, setLive] = useState<Live | null>(null);
  const [name, setName] = useState(info.name);
  const [starred, setStarred] = useState(info.starred);
  const [tags, setTags] = useState(info.tags);
  const [panel, setPanel] = useState<Panel>(null);
  const [sharing, setSharing] = useState(false);
  const [filing, setFiling] = useState(false);
  const [filed, setFiled] = useState(info.extras.archive);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [origin, setOrigin] = useState(info.origin);
  const [comments, setComments] = useState<Comment[]>([]);
  const [focus, setFocus] = useState<number | null>(null);
  const [draft, setDraft] = useState<{ sel: Selection } | null>(null);
  const handle = useRef<Handle | null>(null);
  const canEdit = info.level === "edit" || info.level === "owner";
  const canComment = canEdit || info.level === "comment";
  const editable = canEdit && info.editor && !info.trashed_at;

  const fail = useCallback(
    (e: unknown) => setError(e instanceof OfficeError ? e.message || w.network : w.error),
    [w.error, w.network],
  );

  useEffect(() => {
    if (!info.editor) return;
    let session: Live | null = null;
    let off = false;
    void codecOf(info.kind).then((codec) => {
      if (!codec || off) return;
      session = new Live(info.id, info.epoch, editable, codec, () => void reload());
      setLive(session);
      void session.start(info.content, info.seeded, me);
    });
    return () => {
      off = true;
      session?.destroy();
    };
  }, [info, editable, me, reload]);

  const state = useSyncExternalStore(
    useCallback((fn: () => void) => live?.subscribe(fn) ?? (() => undefined), [live]),
    () => live?.state ?? null,
    () => null,
  );

  // Comments follow the date the server announces at each exchange.
  const stamp = state?.comments ?? null;
  const loadComments = useCallback(
    () => call<{ comments: Comment[] }>("GET", `doc/${info.id}/comments`).then((r) => setComments(r.comments), fail),
    [info.id, fail],
  );
  useEffect(() => void loadComments(), [loadComments, stamp]);
  // Someone else renamed the document: show it, unless the name is being typed here.
  const [seenName, setSeenName] = useState(info.name);
  if (state?.name && state.name !== seenName) {
    setSeenName(state.name);
    if (name === seenName) setName(state.name);
  }

  async function act(fn: () => Promise<unknown>): Promise<boolean> {
    setError("");
    try {
      await fn();
      return true;
    } catch (e) {
      fail(e);
      return false;
    }
  }
  const patch = (body: Partial<DocCard>) => act(() => call("PATCH", `doc/${info.id}`, body));
  const flush = async () => live?.flush();
  const openComment = useCallback((id: number) => {
    setFocus(id);
    setPanel("comments");
  }, []);
  const onHandle = useCallback((h: Handle) => {
    handle.current = h;
  }, []);
  const getHandle = useCallback(() => handle.current, []);

  async function download(ext: string) {
    await flush();
    saveFile(`/office/files/${info.id}/${ext === "original" ? ext : `export/${ext}`}`);
  }
  async function closeComment(c: Comment, status: Comment["status"]) {
    if (status === "accepted" && !handle.current?.apply(c)) return setError(w.lost);
    await act(() => call("POST", `doc/${info.id}/comments/${c.id}`, { status }));
    await loadComments();
  }

  const peers = useMemo(() => [...new Map(state?.peers.map((p) => [p.id, p])).values()], [state?.peers]);
  const openCount = comments.filter((c) => !c.parent_id && c.status === "open").length;
  const { icon: Icon, color } = KIND[info.kind] ?? KIND.file;
  const status = !editable
    ? canComment && info.editor
      ? w.canComment
      : w.readOnly
    : state?.status === "saving"
      ? w.saving
      : state?.status === "saved" && state.ready
        ? w.saved
        : "";
  const tabs: { id: Exclude<Panel, null>; icon: typeof History; label: string }[] = [
    { id: "comments", icon: MessageSquare, label: w.comments },
    ...(info.editor ? [{ id: "versions" as const, icon: History, label: w.versions }] : []),
    ...(editable ? [{ id: "assistant" as const, icon: Sparkles, label: w.assistant }] : []),
  ];

  return (
    <div className="flex h-[calc(100dvh-46px)] flex-col max-md:h-[calc(100dvh-46px-4.5rem-env(safe-area-inset-bottom))]">
      <header className="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line bg-surface px-2 py-1.5 md:px-3">
        <Link
          href={info.folder_id && info.trail.length ? `/office?folder=${info.folder_id}` : "/office"}
          aria-label={w.back}
          title={w.back}
          className="inline-flex size-8 items-center justify-center rounded-md hover:bg-gray-100 dark:hover:bg-gray-800 pointer-coarse:size-11"
        >
          <ArrowLeft className="size-4 rtl:rotate-180" aria-hidden />
        </Link>
        <Icon className={`size-5 shrink-0 ${color}`} aria-hidden />
        <input
          aria-label={w.name}
          value={name}
          disabled={!canEdit || !!info.trashed_at}
          maxLength={190}
          onChange={(e) => setName(e.target.value)}
          onBlur={() => {
            const next = name.trim();
            if (!next) setName(seenName);
            else if (next !== seenName) void patch({ name: next }).then((ok) => ok && setSeenName(next));
          }}
          onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
          className="h-8 max-w-[22rem] min-w-24 flex-1 truncate rounded-md border border-transparent bg-transparent px-1.5 font-semibold hover:border-line focus:border-line disabled:hover:border-transparent"
        />
        <Tool
          icon={Star}
          label={starred ? w.unstar : w.star}
          active={starred}
          onClick={() => {
            setStarred(!starred);
            void act(() => call("POST", `doc/${info.id}/do/star`, { starred: !starred }));
          }}
        />
        {origin?.href && (
          <Link href={origin.href} className="max-w-40 truncate text-xs text-brand hover:underline max-md:hidden">
            {origin.label}
          </Link>
        )}
        {filed && (
          <span className="flex shrink-0 items-center gap-1 text-xs text-green-700 max-md:hidden dark:text-green-400">
            <Archive className="size-3.5" aria-hidden />
            {filed.href ? (
              <Link href={filed.href} className="hover:underline">
                {fill(w.archivedOn, { n: dateText(filed.at, locale) })}
              </Link>
            ) : (
              fill(w.archivedOn, { n: dateText(filed.at, locale) })
            )}
          </span>
        )}
        <span className="me-auto text-xs text-muted" role="status">
          {notice || status}
        </span>
        <span className="flex -space-x-1.5" aria-label={peers.map((p) => p.name).join(", ")}>
          {peers.slice(0, 5).map((p) => (
            <Avatar key={p.id} person={p} small />
          ))}
          {peers.length > 5 && <span className="ps-3 text-xs text-muted">+{peers.length - 5}</span>}
        </span>
        {tabs.map((t) => (
          <Tool
            key={t.id}
            icon={t.icon}
            label={t.label}
            active={panel === t.id}
            onClick={() => setPanel(panel === t.id ? null : t.id)}
          >
            {t.id === "comments" && openCount > 0 && <span className="text-xs tabular-nums">{openCount}</span>}
          </Tool>
        ))}
        <Menu icon={Ellipsis} label={w.more}>
          {(close) => (
            <>
              {info.exports.map((ext) => (
                <MenuItem key={ext} icon={Download} onClick={() => (void download(ext), close())}>
                  {w.download} · {EXPORTS[ext] ?? ext}
                </MenuItem>
              ))}
              {info.original && (
                <MenuItem icon={Download} onClick={() => (void download("original"), close())}>
                  {w.original}
                </MenuItem>
              )}
              {info.editor && (
                <MenuItem icon={Printer} onClick={() => (handle.current?.print(), close())}>
                  {w.print}
                </MenuItem>
              )}
              {info.offers.includes("archive") && canEdit && !info.trashed_at && (
                <MenuItem icon={Archive} onClick={() => (setFiling(true), close())}>
                  {w.archiveMore}
                </MenuItem>
              )}
              {info.can_publish && (
                <MenuItem
                  icon={Upload}
                  onClick={() => {
                    close();
                    void act(async () => {
                      await flush();
                      await call("POST", `doc/${info.id}/do/publish`);
                      setOrigin((await call<DocInfo>("GET", `doc/${info.id}`)).origin);
                      setNotice(`${w.published} ${info.origin?.label ?? ""}`);
                      setTimeout(() => setNotice(""), 6000);
                    });
                  }}
                >
                  {w.publish} {origin?.label}
                </MenuItem>
              )}
              <MenuItem
                icon={Copy}
                onClick={() => {
                  close();
                  void act(async () => {
                    await flush();
                    const d = await call<DocCard>("POST", `doc/${info.id}/do/duplicate`);
                    router.push(`/office/${d.id}`);
                  });
                }}
              >
                {w.duplicate}
              </MenuItem>
              {canEdit && (
                <div className="border-t border-line p-2">
                  <TagsField
                    label={w.tags}
                    value={tags}
                    onChange={(v) => {
                      setTags(v);
                      void patch({ tags: v });
                    }}
                  />
                </div>
              )}
              {info.level === "owner" && !info.source && !info.trashed_at && (
                <MenuItem
                  icon={Trash2}
                  danger
                  onClick={() => {
                    close();
                    void act(async () => {
                      await flush();
                      await call("POST", `doc/${info.id}/do/trash`);
                      router.push("/office");
                    });
                  }}
                >
                  {w.toTrash}
                </MenuItem>
              )}
            </>
          )}
        </Menu>
        {info.can_share && (
          <button type="button" className="btn-primary" onClick={() => setSharing(true)}>
            <Share2 className="size-4" aria-hidden />
            <span className="max-sm:sr-only">{w.share}</span>
          </button>
        )}
      </header>
      {state?.status === "offline" && (
        <p role="status" className="bg-warning-subtle px-4 py-1.5 text-sm text-warning-text">
          {w.offline}
        </p>
      )}
      {error && (
        <p role="alert" className="flex items-center gap-2 bg-danger-subtle px-4 py-1.5 text-sm text-danger-text">
          <span className="me-auto">{error}</span>
          <button type="button" aria-label={w.close} onClick={() => setError("")}>
            <X className="size-4" aria-hidden />
          </button>
        </p>
      )}
      {info.trashed_at && (
        <p className="flex items-center gap-3 bg-warning-subtle px-4 py-1.5 text-sm text-warning-text">
          {w.trash}
          <button
            type="button"
            className="btn-secondary"
            onClick={() =>
              void act(() => call("POST", `doc/${info.id}/do/take-out`)).then((ok) => (ok ? reload() : undefined))
            }
          >
            {w.restore}
          </button>
        </p>
      )}
      <div className="relative flex min-h-0 flex-1">
        {!info.editor ? (
          <FileView
            info={info}
            canOpen={canEdit && info.openable}
            onOpen={() =>
              void act(() => call("POST", `doc/${info.id}/do/open`)).then((ok) => (ok ? reload() : undefined))
            }
          />
        ) : live && state?.ready && info.kind === "sheet" ? (
          <SheetEditor
            live={live}
            canEdit={editable}
            comments={comments}
            onHandle={onHandle}
            onOpenComment={openComment}
          />
        ) : live && state?.ready && info.kind === "slides" ? (
          <SlidesEditor
            docId={info.id}
            live={live}
            canEdit={editable}
            comments={comments}
            onHandle={onHandle}
            onOpenComment={openComment}
            onError={fail}
          />
        ) : live && state?.ready ? (
          <RichEditor
            docId={info.id}
            entity={info.entity_id}
            live={live}
            canEdit={editable}
            paged={info.kind === "word"}
            comments={comments}
            onHandle={onHandle}
            onOpenComment={openComment}
            onError={fail}
          />
        ) : (
          <p className="m-auto text-muted">{w.loading}</p>
        )}
        {panel && (
          <aside
            aria-label={tabs.find((t) => t.id === panel)?.label}
            className="flex w-80 shrink-0 flex-col border-s border-line bg-surface max-lg:absolute max-lg:inset-y-0 max-lg:end-0 max-lg:z-30 max-lg:w-[min(22rem,100%)] max-lg:shadow-lg"
          >
            <div className="flex items-center gap-2 border-b border-line px-3 py-2">
              <h2 className="me-auto text-sm font-semibold">{tabs.find((t) => t.id === panel)?.label}</h2>
              <Tool icon={X} label={w.close} onClick={() => setPanel(null)} />
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto p-3">
              {panel === "comments" && (
                <CommentsPanel
                  comments={comments}
                  canComment={canComment && !info.trashed_at}
                  canEdit={canEdit}
                  canSuggest={info.kind === "note" || info.kind === "word"}
                  focus={focus}
                  draft={draft}
                  onDraft={setDraft}
                  onStart={() => setDraft({ sel: handle.current?.selection() ?? null })}
                  onPost={async (body) => {
                    const ok = await act(() => call("POST", `doc/${info.id}/comments`, body));
                    await loadComments();
                    return ok;
                  }}
                  onGo={(c) => {
                    setFocus(c.id);
                    handle.current?.goTo(c);
                  }}
                  onClose={(c, s) => void closeComment(c, s)}
                  onRemove={(c) => void act(() => call("DELETE", `doc/${info.id}/comments/${c.id}`)).then(loadComments)}
                />
              )}
              {panel === "versions" && (
                <VersionsPanel
                  id={info.id}
                  canEdit={editable}
                  beforeSave={async () => void (await flush())}
                  onRestored={() => void reload()}
                  onError={fail}
                />
              )}
              {panel === "assistant" && <Assistant kind={info.kind} entity={info.entity_id} handle={getHandle} />}
            </div>
          </aside>
        )}
      </div>
      {filing && (
        <ArchiveDialog
          target={{ doc: info.id }}
          entity={info.entity_id}
          before={flush}
          onFiled={() => {
            void act(async () => setFiled((await call<DocInfo>("GET", `doc/${info.id}`)).extras.archive));
            router.refresh();
          }}
          onClose={() => setFiling(false)}
        />
      )}
      {sharing && (
        <ShareDialog
          target="doc"
          id={info.id}
          entity={info.entity_id}
          name={name}
          links={info.links_enabled}
          maxDays={info.link_max_days}
          onClose={() => setSharing(false)}
        />
      )}
    </div>
  );
}

/** A plain file: preview when the browser can show it, else its text and the download. */
export function FileView({
  info,
  base,
  canOpen,
  onOpen,
}: {
  info: Pick<DocInfo, "id" | "mime" | "size" | "kind" | "text" | "name" | "original">;
  /** Address of the file when it is not the one of the document screen (public link). */
  base?: string;
  canOpen?: boolean;
  onOpen?: () => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const src = base ?? `/office/files/${info.id}/original?inline=1`;
  return (
    <div className="flex min-w-0 flex-1 flex-col overflow-auto">
      {(canOpen || info.kind !== "file") && (
        <div className="flex items-center gap-3 border-b border-line bg-brand-subtle px-4 py-2 text-sm">
          <span className="me-auto">{info.kind !== "file" ? w.editorMissing : fill(info.name, {})}</span>
          {canOpen && (
            <button type="button" className="btn-primary" onClick={onOpen}>
              {w.openIn}
            </button>
          )}
        </div>
      )}
      {info.original && info.mime.startsWith("image/") && info.mime !== "image/svg+xml" ? (
        // eslint-disable-next-line @next/next/no-img-element -- private file served by a relay
        <img src={src} alt={info.name} className="m-auto max-h-full max-w-full object-contain p-4" />
      ) : info.original && info.mime === "application/pdf" ? (
        <iframe src={src} title={info.name} className="min-h-0 w-full flex-1" />
      ) : info.original && info.mime === "video/mp4" ? (
        <video src={src} controls className="m-auto max-h-full max-w-full p-4" />
      ) : info.original && info.mime === "audio/mpeg" ? (
        <audio src={src} controls className="m-auto" />
      ) : info.text ? (
        <pre className="mx-auto w-full max-w-3xl p-6 font-sans break-words whitespace-pre-wrap">{info.text}</pre>
      ) : (
        <p className="m-auto p-8 text-center text-muted">
          {w.noPreview}
          <br />
          {sizeText(info.size, locale)}
        </p>
      )}
    </div>
  );
}
