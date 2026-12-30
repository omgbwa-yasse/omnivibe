"use client";

import { Check, CornerDownRight, RotateCcw, Trash2, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { useT } from "@/i18n/client";

import { Avatar } from "./share-dialog";
import { dateText, wordsOf } from "./text";
import type { Comment, Selection } from "./types";

type Post = (body: Record<string, unknown>) => Promise<boolean>;

/** Threads of a document: remarks, answers, and suggestions that an editor accepts or refuses. */
export function CommentsPanel({
  comments,
  canComment,
  canEdit,
  canSuggest,
  focus,
  draft,
  onDraft,
  onStart,
  onPost,
  onGo,
  onClose,
  onRemove,
}: {
  comments: Comment[];
  canComment: boolean;
  canEdit: boolean;
  /** The editor can replace a passage by a suggested text. */
  canSuggest: boolean;
  focus: number | null;
  draft: { sel: Selection } | null;
  onDraft: (d: { sel: Selection } | null) => void;
  onStart: () => void;
  onPost: Post;
  onGo: (c: Comment) => void;
  onClose: (c: Comment, status: Comment["status"]) => void;
  onRemove: (c: Comment) => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [closed, setClosed] = useState(false);
  const top = comments.filter((c) => !c.parent_id && (closed || c.status === "open" || c.id === focus));
  const hasClosed = comments.some((c) => !c.parent_id && c.status !== "open");
  return (
    <div className="grid gap-3">
      {canComment && !draft && (
        <button type="button" className="btn-secondary" onMouseDown={(e) => e.preventDefault()} onClick={onStart}>
          {w.addComment}
        </button>
      )}
      {draft && <Draft sel={draft.sel} canSuggest={canSuggest} onPost={onPost} onDone={() => onDraft(null)} />}
      {top.length === 0 && !draft && <p className="text-sm text-muted">{w.noComments}</p>}
      {top.map((c) => (
        <Thread
          key={c.id}
          c={c}
          replies={comments.filter((r) => r.parent_id === c.id)}
          focused={focus === c.id}
          {...{ canComment, canEdit, canSuggest, onPost, onGo, onClose, onRemove }}
        />
      ))}
      {hasClosed && (
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={closed} onChange={(e) => setClosed(e.target.checked)} />
          {w.showClosed}
        </label>
      )}
    </div>
  );
}

function Draft({
  sel,
  canSuggest,
  onPost,
  onDone,
}: {
  sel: Selection;
  canSuggest: boolean;
  onPost: Post;
  onDone: () => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [body, setBody] = useState("");
  const [suggest, setSuggest] = useState(false);
  const [text, setText] = useState(sel?.text ?? "");
  const [busy, setBusy] = useState(false);
  return (
    <form
      className="grid gap-2 rounded-md border border-brand p-3"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        const ok = await onPost({
          body,
          quote: sel?.text.slice(0, 500) ?? "",
          anchor: sel?.anchor ?? null,
          ...(suggest ? { is_suggestion: true, replacement: text } : {}),
        });
        setBusy(false);
        if (ok) onDone();
      }}
    >
      {sel?.text && <Quote text={sel.text} />}
      {canSuggest && sel?.text && sel.text.length <= 500 && !sel.text.includes("\n") && (
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={suggest} onChange={(e) => setSuggest(e.target.checked)} />
          {w.suggest}
        </label>
      )}
      {suggest && (
        <textarea
          className="input h-auto py-1.5"
          rows={3}
          aria-label={w.suggestText}
          placeholder={w.suggestText}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      )}
      <textarea
        className="input h-auto py-1.5"
        rows={3}
        autoFocus
        aria-label={w.addComment}
        placeholder={w.writeComment}
        value={body}
        onChange={(e) => setBody(e.target.value)}
      />
      <div className="flex gap-2">
        <button className="btn-primary" disabled={busy || (!body.trim() && !suggest)}>
          {suggest ? w.suggest : w.addComment}
        </button>
        <button type="button" className="btn-secondary" onClick={onDone}>
          {w.cancel}
        </button>
      </div>
    </form>
  );
}

const Quote = ({ text }: { text: string }) => (
  <blockquote className="line-clamp-3 border-s-2 border-warning ps-2 text-sm text-muted">{text}</blockquote>
);

function Thread({
  c,
  replies,
  focused,
  canComment,
  canEdit,
  onPost,
  onGo,
  onClose,
  onRemove,
}: {
  c: Comment;
  replies: Comment[];
  focused: boolean;
  canComment: boolean;
  canEdit: boolean;
  onPost: Post;
  onGo: (c: Comment) => void;
  onClose: (c: Comment, status: Comment["status"]) => void;
  onRemove: (c: Comment) => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [text, setText] = useState("");
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    if (focused) ref.current?.scrollIntoView({ block: "nearest" });
  }, [focused]);
  const open = c.status === "open";
  return (
    <article ref={ref} className={`grid gap-2 rounded-md border p-3 ${focused ? "border-brand" : "border-line"}`}>
      <Line c={c} onRemove={onRemove} />
      {c.quote && (
        <button type="button" className="text-start" onClick={() => onGo(c)}>
          <Quote text={c.quote} />
        </button>
      )}
      {c.is_suggestion && (
        <p className="rounded bg-success-subtle px-2 py-1 text-sm text-success-text">
          {c.replacement ? <ins className="no-underline">{c.replacement}</ins> : <del>{c.quote}</del>}
        </p>
      )}
      {c.body && <p className="text-sm break-words whitespace-pre-wrap">{c.body}</p>}
      {replies.map((r) => (
        <div key={r.id} className="grid gap-1 border-s border-line ps-3">
          <Line c={r} onRemove={onRemove} />
          <p className="text-sm break-words whitespace-pre-wrap">{r.body}</p>
        </div>
      ))}
      {!open && (
        <p className="text-sm font-medium text-muted">
          {c.status === "accepted" ? w.accepted : c.status === "refused" ? w.refused : w.resolved}
          {c.closed_by ? ` (${c.closed_by.name})` : ""}
        </p>
      )}
      {canComment && (
        <div className="flex flex-wrap gap-2">
          {open && c.is_suggestion && canEdit && (
            <>
              <button type="button" className="btn-primary" onClick={() => onClose(c, "accepted")}>
                <Check className="size-4" aria-hidden />
                {w.accept}
              </button>
              <button type="button" className="btn-secondary" onClick={() => onClose(c, "refused")}>
                <X className="size-4" aria-hidden />
                {w.refuse}
              </button>
            </>
          )}
          {open && !c.is_suggestion && (canEdit || c.mine) && (
            <button type="button" className="btn-secondary" onClick={() => onClose(c, "resolved")}>
              <Check className="size-4" aria-hidden />
              {w.resolve}
            </button>
          )}
          {!open && c.status !== "accepted" && (canEdit || c.mine) && (
            <button type="button" className="btn-secondary" onClick={() => onClose(c, "open")}>
              <RotateCcw className="size-4" aria-hidden />
              {w.reopen}
            </button>
          )}
        </div>
      )}
      {open && canComment && (
        <form
          className="flex gap-2"
          onSubmit={async (e) => {
            e.preventDefault();
            if (await onPost({ body: text, parent_id: c.id })) setText("");
          }}
        >
          <input
            className="input"
            aria-label={w.reply}
            placeholder={w.reply}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button className="btn-secondary" disabled={!text.trim()} aria-label={w.reply}>
            <CornerDownRight className="size-4" aria-hidden />
          </button>
        </form>
      )}
    </article>
  );
}

function Line({ c, onRemove }: { c: Comment; onRemove: (c: Comment) => void }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  return (
    <div className="flex items-center gap-2 text-sm">
      <Avatar person={c.author} small />
      <span className="truncate font-medium">{c.author.name}</span>
      <span className="me-auto shrink-0 text-xs text-muted">{dateText(c.at, locale)}</span>
      {c.mine && (
        <button
          type="button"
          aria-label={w.deleteComment}
          title={w.deleteComment}
          onClick={() => window.confirm(w.deleteComment) && onRemove(c)}
          className="rounded p-1 text-muted hover:text-danger pointer-coarse:p-3"
        >
          <Trash2 className="size-3.5" aria-hidden />
        </button>
      )}
    </div>
  );
}
