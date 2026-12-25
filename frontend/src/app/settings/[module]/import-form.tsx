"use client";

import { useActionState } from "react";
import { FlaskConical, Upload } from "lucide-react";

import { ActionForm, FormAlert } from "@/components/form";
import { useT } from "@/i18n/client";

import { importSettings, type ImportState } from "../actions";

/** §3.9 transport: import a YAML export, simulated first. */
export function ImportForm({ entityId }: { entityId: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<ImportState, FormData>(importSettings, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <input type="hidden" name="entity_id" value={entityId} />
      <FormAlert state={state} />
      <label htmlFor="config-file" className="text-sm font-medium">
        {t("config.import.file")}
      </label>
      <input id="config-file" name="file" type="file" accept=".yaml,.yml,application/yaml" className="text-sm" />
      <div className="flex flex-wrap gap-2">
        <button type="submit" name="intent" value="simulate" className="btn-secondary" disabled={pending}>
          <FlaskConical className="size-4" aria-hidden /> {t("config.import.simulate")}
        </button>
        <button type="submit" name="intent" value="apply" className="btn-primary" disabled={pending}>
          <Upload className="size-4" aria-hidden /> {t("config.import.apply")}
        </button>
      </div>
      {state.lines && state.lines.length > 0 && (
        <ul className="space-y-1 text-xs" aria-label={t("config.import.report")}>
          {state.lines.map((l) => (
            <li
              key={`${l.module}.${l.key}`}
              className={l.ok ? "text-success-text dark:text-green-300" : "text-danger-text dark:text-red-300"}
            >
              <span className="font-mono">
                {l.module}.{l.key}
              </span>{" "}
              {l.ok ? "✓" : `— ${l.error}`}
            </li>
          ))}
        </ul>
      )}
    </ActionForm>
  );
}
