"use client";

import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { LetterheadRow } from "@/lib/api";

import { saveLetterhead } from "./actions";

/** A05 — header printed on every document of the entity, and the mandatory mentions at the foot. */
export function LetterheadForm({ entityId, head }: { entityId: number; head: LetterheadRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveLetterhead, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="title" label={t("documents.head.title")} defaultValue={head.title} error={err("title")} />
      <TextArea
        name="lines"
        label={t("documents.head.lines")}
        hint={t("documents.head.linesHint")}
        rows={4}
        defaultValue={head.lines}
        error={err("lines")}
      />
      <TextArea
        name="footer"
        label={t("documents.head.footer")}
        hint={t("documents.head.footerHint")}
        rows={3}
        defaultValue={head.footer}
        error={err("footer")}
      />
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
