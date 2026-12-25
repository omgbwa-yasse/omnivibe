import { History, Mail, MessageSquareText, Pencil, Play, Plus } from "lucide-react";

import type { FieldMeta, HistoryEntry } from "@/lib/apps";
import { actionLabel, type AppsText } from "@/lib/apps-text";

import { NoteForm } from "./note-form";
import { RecordCollab } from "./record-collab";
import type { Thread } from "@/lib/collab";

const ICONS = { create: Plus, update: Pencil, note: MessageSquareText, message: Mail } as const;

function show(v: unknown, f: FieldMeta | undefined, text: AppsText): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "boolean") return v ? text.yes : text.no;
  const choice = f?.choices?.find((c) => c.value === String(v));
  return choice ? choice.label : String(v);
}

/**  's chatter: who did what and when (audit log), and internal notes, newest first. */
export function Chatter({
  collab,
  entityId,
  meId,
  entries: auditEntries,
  fields,
  endpoint,
  id,
  page,
  canWrite,
  text,
  locale,
}: {
  collab?: Thread | null;
  entityId?: number;
  meId?: number;
  entries: HistoryEntry[];
  fields: FieldMeta[];
  endpoint: string;
  id: string;
  page: string;
  canWrite: boolean;
  text: AppsText;
  locale: string;
}) {
  const byName = new Map(fields.map((f) => [f.name, f]));
  // Messages and notes of the core thread, merged with the audit trail, newest first.
  const entries: HistoryEntry[] = [
    ...auditEntries,
    ...(collab?.messages ?? []).map((m) => ({
      id: -m.id,
      at: m.at,
      action: m.kind === "comment" ? "message" : "note",
      actor: m.author,
      data: { text: m.body },
    })),
  ].sort((a, b) => b.at.localeCompare(a.at));
  const when = new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
  });
  return (
    <section className="card p-4" aria-labelledby="chatter">
      <h2 id="chatter" className="mb-3 flex items-center gap-2 font-semibold">
        <History className="size-4" aria-hidden /> {text.history}
      </h2>
      {canWrite &&
        (collab ? (
          <RecordCollab
            data={collab}
            endpoint={endpoint}
            id={id}
            page={page}
            entityId={entityId ?? 0}
            meId={meId ?? 0}
            lang={locale === "en" ? "en" : "fr"}
          />
        ) : (
          <NoteForm endpoint={endpoint} id={id} page={page} text={text} />
        ))}
      {entries.length === 0 ? (
        <p className="text-sm text-muted">{text.noHistory}</p>
      ) : (
        <ol className="mt-3 flex flex-col gap-3">
          {entries.map((e) => {
            const Icon = ICONS[e.action as keyof typeof ICONS] ?? Play;
            const who = e.actor ?? text.system;
            const changes = Object.entries(e.data?.changes ?? {});
            return (
              <li key={e.id} className="flex gap-3 border-t border-line pt-3 first:border-0 first:pt-0">
                <span className="mt-0.5 rounded-full bg-brand-subtle p-1.5 text-brand">
                  <Icon className="size-3.5" aria-hidden />
                </span>
                <div className="min-w-0 flex-1 text-sm">
                  <p>
                    <span className="font-medium">{who}</span>{" "}
                    {e.action === "create"
                      ? text.evCreate
                      : e.action === "update"
                        ? text.evUpdate
                        : e.action === "note"
                          ? text.evNote
                          : e.action === "message"
                            ? locale === "en"
                              ? "sent a message"
                              : "a envoyé un message"
                            : `${text.evAction} « ${actionLabel(e.action.replace(/_/g, "-"), locale)} »`}{" "}
                    <time dateTime={e.at} className="text-muted">
                      · {when.format(new Date(e.at))}
                    </time>
                  </p>
                  {e.data?.text && (
                    <p className="mt-1 whitespace-pre-line rounded-md bg-gray-50 p-2 dark:bg-gray-800">{e.data.text}</p>
                  )}
                  {e.data?.reason && <p className="mt-1 text-muted">{e.data.reason}</p>}
                  {e.action !== "create" && changes.length > 0 && (
                    <ul className="mt-1 text-muted">
                      {changes.map(([name, [a, b]]) => (
                        <li key={name}>
                          {byName.get(name)?.label ?? name} : {show(a, byName.get(name), text)} →{" "}
                          <span className="text-fg">{show(b, byName.get(name), text)}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
