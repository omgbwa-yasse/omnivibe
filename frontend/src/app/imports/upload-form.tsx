"use client";

import { useActionState, useState } from "react";
import { Upload } from "lucide-react";

import { ActionForm, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ImporterRow } from "@/lib/api";

import { analyseFile } from "./actions";

/** Step 1 — what to import and which file. */
export function UploadForm({ entityId, importers }: { entityId: number; importers: ImporterRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(analyseFile, {});
  const [code, setCode] = useState(importers[0]?.code ?? "");
  const current = importers.find((i) => i.code === code);
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Select
        name="importer"
        label={t("imports.what")}
        value={code}
        onChange={(e) => setCode(e.target.value)}
        error={err("importer")}
        options={importers.map((i) => ({ value: i.code, label: i.label }))}
      />
      {current?.help && <p className="text-sm text-muted">{current.help}</p>}
      <div className="flex flex-col gap-1">
        <label htmlFor="import-file" className="font-medium">
          {t("imports.file")}{" "}
          <span aria-hidden className="text-danger-text">
            *
          </span>
        </label>
        <input
          id="import-file"
          name="file"
          type="file"
          required
          accept=".csv,.txt,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          aria-describedby="import-file-hint"
          aria-invalid={err("file") ? true : undefined}
          className="input"
        />
        <span id="import-file-hint" className="text-sm text-muted">
          {t("imports.fileHint")}
        </span>
        {err("file") && <span className="text-sm text-danger-text">{err("file")}</span>}
      </div>
      {current && (
        <details className="text-sm">
          <summary className="cursor-pointer text-brand">{t("imports.columns")}</summary>
          <ul className="mt-2 space-y-1">
            {current.fields.map((f) => (
              <li key={f.name}>
                <span className="font-medium">{f.label}</span>
                {f.required && <span className="text-danger-text"> *</span>}
                {f.help && <span className="text-muted"> — {f.help}</span>}
              </li>
            ))}
          </ul>
        </details>
      )}
      <div>
        <button type="submit" className="btn-primary" disabled={pending || !current}>
          <Upload className="size-4" aria-hidden /> {t("imports.analyse")}
        </button>
      </div>
    </ActionForm>
  );
}
