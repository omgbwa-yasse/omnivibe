"use client";

import { useActionState } from "react";

import { ActionForm, type FormState } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { useT } from "@/i18n/client";

import { deleteAttachment, uploadAttachment } from "./actions";

type File = { id: string; title: string; size: number; medical: boolean };

const ACCEPT = ".pdf,.png,.jpg,.jpeg,.heic,.webp,.docx,.xlsx,.csv,.txt,.mp4";

/** F16 — attachments of an incident, hazard or inspection: list, upload, removal (rights checked by the API). */
export function Files({
  kind,
  targetId,
  files,
  canAdd,
  canRemove,
  medical,
}: {
  kind: "incidents" | "hazards" | "inspections";
  targetId: string;
  files: File[];
  canAdd: boolean;
  canRemove: boolean;
  medical?: boolean;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(uploadAttachment, {});
  return (
    <div className="space-y-2 text-sm">
      {files.length > 0 && (
        <ul className="space-y-1">
          {files.map((f) => (
            <li key={f.id} className="flex flex-wrap items-center gap-2">
              <a href={`/ohs/attachments/${f.id}`} target="_blank" rel="noreferrer" className="text-brand underline">
                {f.title}
              </a>
              <span className="text-xs text-muted">{Math.max(1, Math.round(f.size / 1024))} Ko</span>
              {f.medical && <span className="text-xs text-danger-text">{t("ohs.files.medical")}</span>}
              {canRemove && (
                <SubmitForm action={deleteAttachment} label={t("ohs.files.remove")} tone="secondary">
                  <input type="hidden" name="id" value={f.id} />
                </SubmitForm>
              )}
            </li>
          ))}
        </ul>
      )}
      {canAdd && (
        <ActionForm action={action} state={state} noValidate className="flex flex-wrap items-end gap-2">
          <input type="hidden" name="kind" value={kind} />
          <input type="hidden" name="id" value={targetId} />
          <label className="flex min-w-56 flex-col gap-1">
            <span className="text-muted">{t("ohs.files.file")}</span>
            <input type="file" name="file" required accept={ACCEPT} className="text-sm" />
          </label>
          <input
            name="title"
            aria-label={t("ohs.files.title")}
            placeholder={t("ohs.files.title")}
            className="input h-9 min-w-40 flex-1"
          />
          {medical && (
            <label className="flex items-center gap-1">
              <input type="checkbox" name="medical" /> {t("ohs.files.medicalBox")}
            </label>
          )}
          <button type="submit" className="btn-secondary h-9 text-sm" disabled={pending}>
            {t("ohs.files.add")}
          </button>
          {(state.error || state.fields) && (
            <span role="alert" className="w-full text-xs text-danger">
              {Object.values(state.fields ?? {})[0]?.[0] ?? state.error}
            </span>
          )}
          {state.ok && <span className="w-full text-xs text-success">{state.ok}</span>}
        </ActionForm>
      )}
    </div>
  );
}
