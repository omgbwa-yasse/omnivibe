"use client";

import { useActionState, useState } from "react";
import {
  Bell,
  BellOff,
  CalendarClock,
  Check,
  Mail,
  MessageSquareText,
  Paperclip,
  Phone,
  Upload,
  Users,
  X,
} from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, type FormState } from "@/components/form";
import { Picker } from "@/components/picker";
import type { Thread, ThreadActivity } from "@/lib/collab";

import { addAttachment, markDone, planActivity, postMessage, removeAttachment, toggleFollow } from "./collab-actions";

type Lang = "fr" | "en";
const T = {
  fr: {
    send: "Envoyer un message",
    note: "Noter",
    plan: "Planifier une activité",
    files: "Pièces jointes",
    follow: "Suivre",
    unfollow: "Ne plus suivre",
    followers: "Abonnés",
    msgPh: "Message aux abonnés…",
    notePh: "Note interne (non notifiée)…",
    post: "Envoyer",
    log: "Noter",
    kind: "Type",
    summary: "À faire",
    due: "Échéance",
    who: "Responsable",
    me: "Moi",
    details: "Précisions",
    save: "Planifier",
    activities: "Activités prévues",
    late: "En retard",
    today: "Aujourd'hui",
    done: "Fait",
    feedback: "Compte rendu (facultatif)",
    cancel: "Annuler l'activité",
    add: "Ajouter un fichier",
    remove: "Retirer",
    kinds: { todo: "À faire", call: "Appel", meeting: "Réunion", email: "E-mail", upload: "Document à fournir" },
  },
  en: {
    send: "Send message",
    note: "Log note",
    plan: "Schedule activity",
    files: "Attachments",
    follow: "Follow",
    unfollow: "Unfollow",
    followers: "Followers",
    msgPh: "Message to followers…",
    notePh: "Internal note (not notified)…",
    post: "Send",
    log: "Log",
    kind: "Type",
    summary: "Summary",
    due: "Due date",
    who: "Assigned to",
    me: "Me",
    details: "Details",
    save: "Schedule",
    activities: "Planned activities",
    late: "Late",
    today: "Today",
    done: "Done",
    feedback: "Feedback (optional)",
    cancel: "Cancel activity",
    add: "Add a file",
    remove: "Remove",
    kinds: { todo: "To do", call: "Call", meeting: "Meeting", email: "E-mail", upload: "Document to provide" },
  },
} as const;

const KIND_ICON = { todo: Check, call: Phone, meeting: Users, email: Mail, upload: Upload } as const;

function Hidden({ endpoint, id, page }: { endpoint: string; id: string; page: string }) {
  return (
    <>
      <input type="hidden" name="__endpoint" value={endpoint} />
      <input type="hidden" name="__id" value={id} />
      <input type="hidden" name="__page" value={page} />
    </>
  );
}

const size = (n: number) =>
  n < 1024 ? `${n} o` : n < 1024 * 1024 ? `${Math.round(n / 1024)} Ko` : `${(n / 1024 / 1024).toFixed(1)} Mo`;

/**  's chatter toolbar on any record: message, note, activity, attachments, followers. */
export function RecordCollab({
  data,
  endpoint,
  id,
  page,
  entityId,
  meId,
  lang,
}: {
  data: Thread;
  endpoint: string;
  id: string;
  page: string;
  entityId: number;
  meId: number;
  lang: Lang;
}) {
  const t = T[lang];
  const [mode, setMode] = useState<"" | "comment" | "note" | "activity" | "files">("");
  const [msgState, msgRun, msgPending] = useActionState<FormState, FormData>(postMessage, {});
  const [actState, actRun, actPending] = useActionState<FormState, FormData>(planActivity, {});
  const [, followRun] = useActionState<FormState, FormData>(toggleFollow, {});
  const [fileState, fileRun, filePending] = useActionState<FormState, FormData>(addAttachment, {});
  const hidden = <Hidden endpoint={endpoint} id={id} page={page} />;
  const tab = (m: typeof mode, label: string, Icon: typeof Mail) => (
    <button
      type="button"
      aria-pressed={mode === m}
      onClick={() => setMode(mode === m ? "" : m)}
      className={mode === m ? "btn-primary" : "btn-secondary"}
    >
      <Icon className="size-4" aria-hidden /> {label}
    </button>
  );
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        {tab("comment", t.send, Mail)}
        {tab("note", t.note, MessageSquareText)}
        {tab("activity", t.plan, CalendarClock)}
        <span className="ms-auto flex items-center gap-2">
          <button
            type="button"
            aria-pressed={mode === "files"}
            onClick={() => setMode(mode === "files" ? "" : "files")}
            className="btn-secondary"
            title={t.files}
          >
            <Paperclip className="size-4" aria-hidden /> {data.attachments.length}
            <span className="sr-only">{t.files}</span>
          </button>
          <ActionForm action={followRun} state={{}}>
            {hidden}
            <input type="hidden" name="follow" value={data.following ? "0" : "1"} />
            <button className="btn-secondary">
              {data.following ? <BellOff className="size-4" aria-hidden /> : <Bell className="size-4" aria-hidden />}
              {data.following ? t.unfollow : t.follow}
            </button>
          </ActionForm>
          <span
            className="inline-flex items-center gap-1 text-sm text-muted"
            title={data.followers.map((f) => f.name).join(", ")}
          >
            <Users className="size-4" aria-hidden /> {data.followers.length}
            <span className="sr-only">{t.followers}</span>
          </span>
        </span>
      </div>

      {(mode === "comment" || mode === "note") && (
        <ActionForm action={msgRun} state={msgState} className="flex flex-col gap-2">
          {hidden}
          <input type="hidden" name="kind" value={mode} />
          <label htmlFor="collab-text" className="sr-only">
            {mode === "comment" ? t.send : t.note}
          </label>
          <textarea
            id="collab-text"
            name="text"
            rows={3}
            required
            maxLength={8000}
            autoFocus
            placeholder={mode === "comment" ? t.msgPh : t.notePh}
            className={`input h-auto py-1.5 ${mode === "note" ? "bg-amber-50 dark:bg-amber-900/20" : ""}`}
          />
          <div>
            <button className="btn-primary" disabled={msgPending}>
              {mode === "comment" ? t.post : t.log}
            </button>
          </div>
          <FormAlert state={msgState.ok ? {} : msgState} />
        </ActionForm>
      )}

      {mode === "activity" && (
        <ActionForm
          action={actRun}
          state={actState}
          className="grid gap-3 rounded-md border border-line p-3 sm:grid-cols-2"
        >
          {hidden}
          <div className="sm:col-span-2">
            <FormAlert state={actState.ok ? {} : actState} />
          </div>
          <Select
            name="kind"
            label={t.kind}
            defaultValue="todo"
            options={(Object.keys(t.kinds) as (keyof typeof t.kinds)[]).map((k) => ({ value: k, label: t.kinds[k] }))}
          />
          <Field
            name="due_date"
            label={t.due}
            type="date"
            required
            defaultValue={new Date().toISOString().slice(0, 10)}
          />
          <Field name="summary" label={t.summary} required />
          <div className="flex flex-col gap-1">
            <span className="text-sm font-medium">{t.who}</span>
            <Picker
              name="assignee_id"
              options={[{ value: meId, label: t.me }]}
              defaultValue={meId}
              label={t.who}
              source={{ endpoint: "me/colleagues", labelField: "name", entity: entityId }}
            />
          </div>
          <div className="sm:col-span-2">
            <TextArea name="note" label={t.details} rows={2} />
          </div>
          <div className="sm:col-span-2">
            <button className="btn-primary" disabled={actPending}>
              {t.save}
            </button>
          </div>
        </ActionForm>
      )}

      {mode === "files" && (
        <div className="flex flex-col gap-2 rounded-md border border-line p-3">
          <ActionForm action={fileRun} state={fileState} className="flex flex-wrap items-center gap-2">
            {hidden}
            <label className="sr-only" htmlFor="collab-file">
              {t.add}
            </label>
            <input id="collab-file" type="file" name="file" required className="text-sm" />
            <button className="btn-secondary" disabled={filePending}>
              <Upload className="size-4" aria-hidden /> {t.add}
            </button>
            <FormAlert state={fileState.ok ? {} : fileState} />
          </ActionForm>
          <ul className="flex flex-col gap-1 text-sm">
            {data.attachments.map((a) => (
              <li key={a.id} className="flex items-center gap-2">
                <Paperclip className="size-3.5 text-muted" aria-hidden />
                <a
                  className="text-brand hover:underline"
                  href={`/apps/attachment?${new URLSearchParams({ endpoint, id, aid: String(a.id) })}`}
                >
                  {a.name}
                </a>
                <span className="text-xs text-muted">
                  {size(a.size)} · {a.by}
                </span>
                {a.by_id === meId && <RemoveFile aid={a.id} hidden={hidden} label={t.remove} />}
              </li>
            ))}
          </ul>
        </div>
      )}

      {data.activities.length > 0 && (
        <section aria-label={t.activities} className="flex flex-col gap-1">
          <h3 className="text-sm font-semibold">{t.activities}</h3>
          <ul className="flex flex-col gap-1">
            {data.activities.map((a) => (
              <ActivityItem key={a.id} a={a} hidden={hidden} t={t} />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function RemoveFile({ aid, hidden, label }: { aid: number; hidden: React.ReactNode; label: string }) {
  const [, run, pending] = useActionState<FormState, FormData>(removeAttachment, {});
  return (
    <ActionForm action={run} state={{}}>
      {hidden}
      <input type="hidden" name="aid" value={aid} />
      <button className="text-xs text-danger-text underline" disabled={pending} aria-label={label}>
        <X className="size-3.5" aria-hidden />
      </button>
    </ActionForm>
  );
}

function ActivityItem({ a, hidden, t }: { a: ThreadActivity; hidden: React.ReactNode; t: (typeof T)[Lang] }) {
  const [state, run, pending] = useActionState<FormState, FormData>(markDone, {});
  const [open, setOpen] = useState(false);
  const Icon = KIND_ICON[a.kind] ?? Check;
  const tone = a.late ? "text-danger-text" : a.today ? "text-warning-text" : "text-success-text";
  return (
    <li className="rounded-md border border-line p-2 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Icon className={`size-4 ${tone}`} aria-hidden />
        <span className={`font-medium ${tone}`}>
          {a.late ? t.late : a.today ? t.today : new Date(a.due_date).toLocaleDateString()}
        </span>
        <span>{a.summary}</span>
        <span className="text-muted">· {a.assignee}</span>
        <button type="button" className="ms-auto btn-secondary px-2 py-0.5" onClick={() => setOpen(!open)}>
          <Check className="size-3.5" aria-hidden /> {t.done}
        </button>
      </div>
      {a.note && <p className="mt-1 whitespace-pre-line text-muted">{a.note}</p>}
      {open && (
        <ActionForm action={run} state={state} className="mt-2 flex flex-wrap items-end gap-2">
          {hidden}
          <input type="hidden" name="aid" value={a.id} />
          <input name="feedback" placeholder={t.feedback} aria-label={t.feedback} className="input min-w-48 flex-1" />
          <button className="btn-primary" disabled={pending}>
            {t.done}
          </button>
          <button name="cancel" value="1" className="btn-secondary" disabled={pending}>
            {t.cancel}
          </button>
          <FormAlert state={state.ok ? {} : state} />
        </ActionForm>
      )}
    </li>
  );
}
