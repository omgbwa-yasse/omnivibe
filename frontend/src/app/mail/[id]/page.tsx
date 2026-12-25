import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowDownLeft, ArrowUpRight, CircleCheck, FileDown, Lock, Pencil, Reply, TriangleAlert } from "lucide-react";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Mail,
  Task,
  archivesPermissions,
  filingPlan,
  mailDocuments,
  type FilingNodeRow,
  type MailDocuments,
  Unit,
  allRows,
  findRow,
  mailHistory,
  mailCircuit,
  request,
  type Me,
  type HistoryRow,
  type MailRow,
  type TaskRow,
  type UnitRow,
} from "@/lib/api";
import { MAIL_FLOW, TASK_STATUS_TONE, formatDate, formatDateTime } from "@/lib/labels";

import { ActionPanel } from "./action-panel";
import { MailAttachments } from "./attachments";
import { RecordCollab } from "../../apps/record-collab";
import { CircuitPanel } from "./circuit-panel";
import { thread, type Thread } from "@/lib/collab";

/** A12 — Mail record: status bar, details, thread, history, and the actions the API allows. */
export default async function MailDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ registered?: string }>;
}) {
  const { id } = await params;
  const { registered } = await searchParams;
  const { t, intl, timeZone } = await getT();

  let mail: MailRow | null;
  let units: UnitRow[] = [];
  let history: HistoryRow[] = [];
  let processing: TaskRow[] = [];
  let attachments: MailDocuments | null = null;
  let filingNodes: FilingNodeRow[] = [];
  let canAttach = false;
  let collab: Thread | null = null;
  let circuit: Awaited<ReturnType<typeof mailCircuit>> = null;
  let me: Me | null = null;
  try {
    mail = await findRow<MailRow>(Mail, id);
    if (mail) {
      const needsUnits = mail.allowed_actions?.includes("assign");
      [units, history] = await Promise.all([
        needsUnits
          ? allRows<UnitRow>(Unit.where("entity", "=", mail.entity_id).orderBy("name", "asc"))
          : Promise.resolve([]),
        mailHistory(mail.id),
      ]);
      [collab, me, circuit] = await Promise.all([
        thread("correspondence/mails", mail.id).catch(() => null),
        request<Me>("GET", "/auth/me").catch(() => null),
        mailCircuit(mail.id),
      ]);
      // Task of the "Processing tasks" add-on, if module 12 and the add-on are installed.
      processing = await allRows<TaskRow>(
        Task.where("source_type", "=", "correspondence.mail")
          .where("source_id", "=", mail.id)
          .where("state", "=", "all"),
        5,
      ).catch(() => []);
      // Attachments of the "Digital documents" add-on (absent when the add-on is not installed).
      attachments = await mailDocuments(mail.id).catch(() => null);
      if (attachments?.configured) {
        [filingNodes, canAttach] = await Promise.all([
          filingPlan(mail.entity_id, true),
          archivesPermissions(mail.entity_id).then((p) => p.add_document),
        ]);
      }
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!mail) notFound();

  const DirIcon = mail.direction === "in" ? ArrowDownLeft : ArrowUpRight;
  const actions = mail.allowed_actions ?? [];
  const flow =
    mail.status === "dismissed"
      ? [...MAIL_FLOW.slice(0, 1), "dismissed" as const]
      : mail.direction === "out"
        ? (["registered", "closed"] as const)
        : MAIL_FLOW;

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("mail.title"), href: "/mail" }, { label: mail.number }]}
        actions={
          <div className="flex gap-2">
            {actions.includes("update") && (
              <Link href={`/mail/${mail.id}/edit`} className="btn-secondary">
                <Pencil className="size-4" aria-hidden /> {t("mail.edit.action")}
              </Link>
            )}
            {mail.direction === "in" && (
              <a href={`/mail/${mail.id}/receipt`} className="btn-secondary">
                <FileDown className="size-4" aria-hidden /> {t("mail.receipt")}
              </a>
            )}
            {mail.direction === "out" && (
              <AddonLink addon="correspondence_sign" href={`/mail/${mail.id}/sign`} label="Faire signer" />
            )}
            {actions.includes("answer") && (
              <Link href={`/mail/new?reply_to=${mail.id}`} className="btn-primary">
                <Reply className="size-4" aria-hidden /> {t("mail.actions.answer")}
              </Link>
            )}
          </div>
        }
      />

      {/* Status bar (design.md §6) */}
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("mail.statusLabel")}
          current={mail.status}
          steps={flow.map((v) => ({ value: v, label: t(`mail.status.${v}`) }))}
        />
      </div>

      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_320px]">
        <div className="flex flex-col gap-4">
          <article className="card p-6">
            {registered && (
              <p
                role="status"
                className="mb-4 flex items-center gap-2 rounded-md bg-success-subtle p-3 text-success-text dark:bg-success/20 dark:text-green-200"
              >
                <CircleCheck className="size-4" aria-hidden /> {t("mail.registeredAs", { number: mail.number })}
              </p>
            )}
            <header className="mb-6">
              <p className="mb-1 flex items-center gap-1.5 font-mono text-sm text-muted">
                <DirIcon className="size-4" aria-hidden /> {mail.number} · {t(`mail.direction.${mail.direction}`)}
              </p>
              <h1
                className={`flex flex-wrap items-center gap-2 text-2xl font-medium ${mail.masked ? "text-muted italic" : ""}`}
              >
                {mail.subject}
                {mail.priority === "urgent" && <Badge tone="danger">{t("mail.priority.urgent")}</Badge>}
                {mail.confidential && (
                  <Badge>
                    <Lock className="me-1 size-3" aria-hidden /> {t("mail.confidential")}
                  </Badge>
                )}
                <Badge tone={mail.has_digital_copy ? "success" : undefined}>
                  {mail.has_digital_copy
                    ? t("mail.digitalYes", { defaultValue: "Pièce jointe numérique" })
                    : t("mail.digitalNo", { defaultValue: "Papier uniquement" })}
                </Badge>
              </h1>
              {mail.masked && <p className="mt-2 text-sm text-muted">{t("mail.masked")}</p>}
            </header>

            <dl className="grid gap-x-8 sm:grid-cols-2">
              <Row label={mail.direction === "in" ? t("mail.from") : t("mail.to")}>
                <Link href={`/contacts/${mail.correspondent_id}`} className="text-brand hover:underline">
                  {mail.correspondent_name}
                </Link>
              </Row>
              <Row label={t("mail.col.date")}>{formatDate(mail.date, intl)}</Row>
              <Row label={t("mail.channelLabel")}>{t(`mail.channel.${mail.channel}`)}</Row>
              <Row label={t("mail.theirReference")}>
                {mail.their_reference || <span className="text-muted">—</span>}
              </Row>
              {mail.direction === "in" && (
                <>
                  <Row label={t("mail.col.assignedTo")}>
                    {mail.assigned_unit_name ?? <span className="text-muted">{t("common.notAssigned")}</span>}
                  </Row>
                  <Row label={t("mail.col.due")}>
                    {mail.overdue ? (
                      <span className="inline-flex items-center gap-1 font-medium text-danger-text dark:text-red-300">
                        <TriangleAlert className="size-4" aria-hidden /> {formatDate(mail.due_on, intl)} (
                        {t("mail.overdueTag")})
                      </span>
                    ) : (
                      formatDate(mail.due_on, intl)
                    )}
                  </Row>
                </>
              )}
              {mail.closed_at && <Row label={t("mail.closedAt")}>{formatDateTime(mail.closed_at, intl, timeZone)}</Row>}
              {mail.dismissal_reason && <Row label={t("mail.dismissalReason")}>{mail.dismissal_reason}</Row>}
            </dl>

            {mail.summary && (
              <>
                <h2 className="mt-6 mb-2 text-lg font-medium">{t("mail.summary")}</h2>
                <p className="whitespace-pre-line">{mail.summary}</p>
              </>
            )}

            {(mail.in_reply_to_id || mail.reply_id) && (
              <>
                <h2 className="mt-6 mb-2 text-lg font-medium">{t("mail.thread")}</h2>
                <ul className="divide-y divide-line rounded-md border border-line text-sm">
                  {mail.in_reply_to_id && (
                    <li className="flex items-center gap-3 px-3 py-2">
                      <span className="text-muted">{t("mail.replyTo")}</span>
                      <Link
                        href={`/mail/${mail.in_reply_to_id}`}
                        className="font-mono font-medium text-brand hover:underline"
                      >
                        {mail.in_reply_to_number}
                      </Link>
                    </li>
                  )}
                  {mail.reply_id && (
                    <li className="flex items-center gap-3 px-3 py-2">
                      <span className="text-muted">{t("mail.repliedBy")}</span>
                      <Link
                        href={`/mail/${mail.reply_id}`}
                        className="font-mono font-medium text-brand hover:underline"
                      >
                        {mail.reply_number}
                      </Link>
                    </li>
                  )}
                </ul>
              </>
            )}
          </article>

          {attachments && (
            <MailAttachments mailId={mail.id} data={attachments} nodes={filingNodes} canAttach={canAttach} />
          )}

          {circuit && !mail.masked && (
            <CircuitPanel
              mailId={mail.id}
              progress={circuit.progress}
              available={circuit.available}
              canStart={!["closed", "dismissed"].includes(mail.status)}
            />
          )}

          {collab && !mail.masked && (
            <section className="card p-6" aria-label={t("mail.collab", { defaultValue: "Pièces jointes et échanges" })}>
              <RecordCollab
                data={collab}
                endpoint="correspondence/mails"
                id={mail.id}
                page={`/mail/${mail.id}`}
                entityId={mail.entity_id}
                meId={me?.id ?? 0}
                lang={intl === "en" ? "en" : "fr"}
              />
              {collab.messages.length > 0 && (
                <ol className="mt-4 flex flex-col gap-2 border-t border-line pt-3 text-sm">
                  {collab.messages.map((m) => (
                    <li
                      key={m.id}
                      className={m.kind === "note" ? "rounded-md bg-amber-50 p-2 dark:bg-amber-900/20" : "p-2"}
                    >
                      <span className="font-medium">{m.author}</span>{" "}
                      <span className="text-muted">· {formatDateTime(m.at, intl, timeZone)}</span>
                      <p className="whitespace-pre-line">{m.body}</p>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}

          <section className="card p-6" aria-labelledby="history">
            <h2 id="history" className="mb-3 text-lg font-medium">
              {t("mail.history.title")}
            </h2>
            {history.length === 0 ? (
              <p className="text-muted">{t("mail.history.empty")}</p>
            ) : (
              <ol className="relative ms-2 border-s border-line">
                {history.map((h, i) => (
                  <li key={i} className="ms-4 pb-4 last:pb-0">
                    <span
                      className="absolute -start-1.5 mt-1.5 size-3 rounded-full border-2 border-surface bg-brand"
                      aria-hidden
                    />
                    <p className="text-sm font-medium">
                      {t(`mail.history.${h.action}`, { defaultValue: h.action })}
                      {typeof h.details.unit === "string" && (
                        <span className="font-normal text-muted"> · {h.details.unit}</span>
                      )}
                      {typeof h.details.reply === "string" && (
                        <span className="font-mono font-normal text-muted"> · {h.details.reply}</span>
                      )}
                    </p>
                    <p className="text-xs text-muted">
                      {formatDateTime(h.at, intl, timeZone)} ·{" "}
                      {t("mail.history.by", { name: h.actor ?? t("mail.history.system") })}
                    </p>
                    {typeof h.details.reason === "string" && <p className="mt-0.5 text-sm">« {h.details.reason} »</p>}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>

        <aside className="card h-fit p-4">
          <h2 className="mb-3 font-medium">{t("mail.actions.title")}</h2>
          <ActionPanel mail={mail} units={units} />
          {processing.length > 0 && (
            <div className="mt-4 border-t border-line pt-4">
              <h3 className="mb-2 text-sm font-medium">{t("tasks.mailTask")}</h3>
              <ul className="flex flex-col gap-1 text-sm">
                {processing.map((task) => (
                  <li key={task.id} className="flex items-center gap-2">
                    <Link href={`/tasks/${task.id}`} className="min-w-0 flex-1 truncate text-brand hover:underline">
                      {task.assignee_name ?? task.unit_name ?? task.title}
                    </Link>
                    <Badge tone={TASK_STATUS_TONE[task.status]}>{t(`tasks.status.${task.status}`)}</Badge>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-line py-2">
      <dt className="w-32 shrink-0 text-sm text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
