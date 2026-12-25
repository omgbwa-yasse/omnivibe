"use client";

import { useActionState, useState } from "react";
import { Save } from "lucide-react";

import { ActionForm, FormAlert, type FormState } from "@/components/form";
import { ModuleIcon } from "@/components/module-icon";
import { useT } from "@/i18n/client";
import type { ModuleRow } from "@/lib/api";

import { saveModules } from "./actions";

/** Choose the modules of the entity. Dependencies are added by the server; core modules are always on. */
export function ModulesForm({ entityId, modules, allOn }: { entityId: number; modules: ModuleRow[]; allOn: boolean }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveModules, {});
  const [mode, setMode] = useState(allOn ? "all" : "chosen");
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <fieldset className="flex flex-col gap-1 text-sm">
        <legend className="sr-only">{t("entities.modulesMode")}</legend>
        <label className="flex items-center gap-2">
          <input type="radio" name="mode" value="all" checked={mode === "all"} onChange={() => setMode("all")} />
          {t("entities.allModules")}
        </label>
        <label className="flex items-center gap-2">
          <input
            type="radio"
            name="mode"
            value="chosen"
            checked={mode === "chosen"}
            onChange={() => setMode("chosen")}
          />
          {t("entities.chosenModules")}
        </label>
      </fieldset>
      {mode === "chosen" && (
        <fieldset className="grid gap-1 sm:grid-cols-2 lg:grid-cols-3">
          <legend className="mb-1 text-sm text-muted">{t("entities.modulesHint")}</legend>
          {modules.map((m) => (
            <label key={m.name} className="flex items-center gap-2 rounded-md border border-line px-2 py-1.5 text-sm">
              <input type="checkbox" name="modules" value={m.name} defaultChecked={!allOn && m.enabled} />
              <ModuleIcon name={m.name} className="size-4 text-muted" />
              {t(`apps.${m.name}`, { defaultValue: m.label })}
              {m.kind === "addon" && <span className="text-xs text-muted">({t("entities.addon")})</span>}
            </label>
          ))}
        </fieldset>
      )}
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
