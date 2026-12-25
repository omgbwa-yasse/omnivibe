"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Upload } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { FilingNodeRow } from "@/lib/api";

import { fileDocument } from "../actions";

export function FileForm({
  entityId,
  nodes,
  today,
  defaultNode,
  folder,
  producers,
  defaultProducer,
}: {
  entityId: number;
  nodes: FilingNodeRow[];
  today: string;
  defaultNode?: string;
  folder?: { id: string; title: string } | null;
  producers: { id: number; name: string; code: string }[];
  defaultProducer?: number | null;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(fileDocument, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <h1 className="text-2xl font-medium">{t("archives.form.title")}</h1>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      {folder && <input type="hidden" name="folder_id" value={folder.id} />}
      {folder && (
        <p className="text-sm text-muted">
          Classé dans le dossier <span className="font-medium text-fg">{folder.title}</span>
        </p>
      )}
      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field
          name="title"
          label={t("archives.form.docTitle")}
          required
          className="sm:col-span-2"
          error={err("title")}
        />
        <Select
          name="node_id"
          label={t("archives.form.node")}
          required
          placeholder={t("archives.form.chooseNode")}
          error={err("node_id")}
          defaultValue={defaultNode}
          options={nodes.map((n) => ({ value: n.id, label: `${n.code} — ${n.title}` }))}
        />
        <Select
          name="producer_id"
          label="Producteur (service)"
          placeholder="—"
          defaultValue={defaultProducer ? String(defaultProducer) : undefined}
          error={err("producer_id")}
          options={producers.map((u) => ({ value: u.id, label: u.code ? `${u.code} · ${u.name}` : u.name }))}
        />
        <Field
          name="document_date"
          label={t("archives.form.date")}
          type="date"
          defaultValue={today}
          error={err("document_date")}
        />
        <Field
          name="file"
          label={t("archives.form.file")}
          type="file"
          required
          accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.docx,.xlsx,.odt,.ods,.txt,.csv"
          hint={t("archives.form.fileHint")}
          className="sm:col-span-2"
          error={err("file")}
        />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="confidential" className="size-4 accent-primary-600" />{" "}
          {t("archives.form.confidential")}
        </label>
      </div>
      <div className="flex justify-end gap-2">
        <Link href="/archives" className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Upload className="size-4" aria-hidden /> {pending ? t("common.saving") : t("archives.form.submit")}
        </button>
      </div>
    </ActionForm>
  );
}
