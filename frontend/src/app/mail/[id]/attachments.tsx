"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Download, FileText, Paperclip } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { FilingNodeRow, MailDocuments } from "@/lib/api";

import { attachToMail } from "../../archives/actions";

/** Add-on "Digital documents": the mail's attachments, filed in the archives (module 14). */
export function MailAttachments({
  mailId,
  data,
  nodes,
  canAttach,
}: {
  mailId: string;
  data: MailDocuments;
  nodes: FilingNodeRow[];
  canAttach: boolean;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(attachToMail, {});
  const err = (f: string) => fieldError(state, f);
  const mailNode = nodes.find((n) => /courrier|mail/i.test(n.title));

  return (
    <section className="card p-6" aria-labelledby="attachments">
      <h2 id="attachments" className="mb-3 flex items-center gap-2 text-lg font-medium">
        <Paperclip className="size-5" aria-hidden /> {t("archives.attachments.title")}
      </h2>
      {data.documents.length === 0 ? (
        <p className="text-sm text-muted">{t("archives.attachments.empty")}</p>
      ) : (
        <ul className="divide-y divide-line rounded-md border border-line">
          {data.documents.map((d) => (
            <li key={d.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
              <FileText className="size-4 text-muted" aria-hidden />
              <Link
                href={`/archives/${d.id}`}
                className={`min-w-0 flex-1 truncate hover:underline ${d.masked ? "text-muted italic" : "text-brand"}`}
              >
                {d.title}
              </Link>
              <span className="font-mono text-xs text-muted">{d.node_code}</span>
              {d.allowed_actions.includes("download") && (
                <a href={`/files/${d.id}`} className="btn-secondary h-8">
                  <Download className="size-3.5" aria-hidden /> {t("archives.detail.download")}
                </a>
              )}
            </li>
          ))}
        </ul>
      )}
      {!data.configured ? (
        <p className="mt-3 text-sm text-muted">{t("archives.attachments.notConfigured")}</p>
      ) : (
        canAttach && (
          <ActionForm
            action={action}
            state={state}
            className="mt-4 grid gap-3 border-t border-line pt-4 sm:grid-cols-[1fr_200px_auto] sm:items-end"
            noValidate
          >
            <input type="hidden" name="mail_id" value={mailId} />
            <div className="sm:col-span-3">
              <FormAlert state={state} />
            </div>
            <Field name="file" label={t("archives.attachments.file")} type="file" required error={err("file")} />
            <Select
              name="node_id"
              label={t("archives.attachments.node")}
              defaultValue={mailNode?.id ?? ""}
              error={err("node")}
              options={nodes.map((n) => ({ value: n.id, label: `${n.code} — ${n.title}` }))}
            />
            <button type="submit" className="btn-primary justify-center" disabled={pending}>
              <Paperclip className="size-4" aria-hidden /> {t("archives.attachments.add")}
            </button>
          </ActionForm>
        )
      )}
    </section>
  );
}
