"use client";

import { useActionState } from "react";
import { Archive, Flame, Landmark, Save, Upload } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { DocumentRow, FilingNodeRow } from "@/lib/api";

import { addVersion, documentTransition, updateDocument } from "../actions";

/** A04–A06, A09, A10 — only the actions listed by the API are shown; Django re-checks them. */
export function DocumentActionPanel({
  doc,
  nodes,
  producers = [],
}: {
  doc: DocumentRow;
  nodes: FilingNodeRow[];
  producers?: { id: number; name: string; code: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(documentTransition, {});
  const [vState, vAction, vPending] = useActionState<FormState, FormData>(addVersion, {});
  const [eState, eAction, ePending] = useActionState<FormState, FormData>(updateDocument, {});
  const can = (a: string) => doc.allowed_actions.includes(a as never);
  const err = (f: string) => fieldError(state, f);
  const any = ["update", "add_version", "close", "destroy", "keep"].some(can);

  if (!any) {
    return (
      <div className="flex flex-col gap-3">
        <FormAlert state={state} />
        <p className="text-sm text-muted">{t("archives.actions.none")}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {can("add_version") && (
        <ActionForm action={vAction} state={vState} className="flex flex-col gap-3" noValidate>
          <FormAlert state={vState} />
          <input type="hidden" name="id" value={doc.id} />
          <Field
            name="file"
            label={t("archives.actions.newVersion")}
            type="file"
            required
            error={fieldError(vState, "file")}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={vPending}>
            <Upload className="size-4" aria-hidden /> {t("archives.actions.upload")}
          </button>
        </ActionForm>
      )}
      {can("update") && (
        <details className="border-t border-line pt-4">
          <summary className="cursor-pointer text-sm font-medium text-muted hover:text-fg">
            {t("archives.edit.action")}
          </summary>
          <ActionForm action={eAction} state={eState} className="mt-3 flex flex-col gap-3" noValidate>
            <FormAlert state={eState} />
            <input type="hidden" name="id" value={doc.id} />
            <Field
              name="title"
              label={t("archives.form.docTitle")}
              required
              defaultValue={doc.masked ? "" : doc.title}
              error={fieldError(eState, "title")}
            />
            <Select
              name="node_id"
              label={t("archives.form.node")}
              defaultValue={doc.node_id}
              error={fieldError(eState, "node")}
              options={nodes.map((n) => ({ value: n.id, label: `${n.code} — ${n.title}` }))}
            />
            <Select
              name="producer_id"
              label="Producteur (service)"
              defaultValue={doc.producer_id ? String(doc.producer_id) : ""}
              error={fieldError(eState, "producer_id")}
              options={[
                { value: "", label: "—" },
                ...producers.map((u) => ({ value: String(u.id), label: u.code ? `${u.code} · ${u.name}` : u.name })),
              ]}
            />
            <Field
              name="document_date"
              label={t("archives.form.date")}
              type="date"
              defaultValue={doc.document_date ?? ""}
            />
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                name="confidential"
                defaultChecked={doc.confidential}
                className="size-4 accent-primary-600"
              />
              {t("archives.form.confidential")}
            </label>
            <button type="submit" className="btn-secondary justify-center" disabled={ePending}>
              <Save className="size-4" aria-hidden /> {t("common.save")}
            </button>
          </ActionForm>
        </details>
      )}
      {(can("close") || can("keep")) && (
        <ActionForm
          action={action}
          state={state}
          className="flex flex-col gap-2 border-t border-line pt-4"
          noValidate
          onSubmitCapture={(e) => {
            const which = ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value;
            const ask = which === "keep" ? t("archives.actions.keepConfirm") : t("archives.actions.closeConfirm");
            if (!window.confirm(ask)) e.preventDefault();
          }}
        >
          <input type="hidden" name="id" value={doc.id} />
          {can("close") && (
            <>
              <button
                type="submit"
                name="action"
                value="close"
                className="btn-secondary justify-center"
                disabled={pending}
              >
                <Archive className="size-4" aria-hidden /> {t("archives.actions.close")}
              </button>
              <p className="text-xs text-muted">{t("archives.actions.closeHint")}</p>
            </>
          )}
          {can("keep") && (
            <button type="submit" name="action" value="keep" className="btn-primary justify-center" disabled={pending}>
              <Landmark className="size-4" aria-hidden /> {t("archives.actions.keep")}
            </button>
          )}
        </ActionForm>
      )}
      {can("destroy") && (
        <details className="border-t border-line pt-4">
          <summary className="cursor-pointer text-sm font-medium text-danger-text dark:text-red-300">
            {t("archives.actions.destroy")}
          </summary>
          <ActionForm
            action={action}
            state={state}
            className="mt-3 flex flex-col gap-3"
            noValidate
            onSubmitCapture={(e) => {
              if (!window.confirm(t("archives.actions.destroyAsk"))) e.preventDefault();
            }}
          >
            <input type="hidden" name="id" value={doc.id} />
            <input type="hidden" name="action" value="destroy_files" />
            <TextArea
              name="reason"
              label={t("archives.actions.destroyReason")}
              required
              rows={2}
              hint={t("archives.actions.destroyHint")}
              error={err("disposal_reason")}
            />
            <button
              type="submit"
              className="btn-secondary justify-center border-danger text-danger-text dark:text-red-300"
              disabled={pending}
            >
              <Flame className="size-4" aria-hidden /> {t("archives.actions.destroyConfirm")}
            </button>
          </ActionForm>
        </details>
      )}
    </div>
  );
}
