"use client";

import { useActionState, useRef } from "react";
import { Eye, RotateCcw, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { TemplateRow } from "@/lib/api";

import { resetTemplate, saveTemplate } from "../actions";

/** Posts the draft to the preview relay in a new tab, without saving it (ActionForm would save). */
function openPreview(form: HTMLFormElement | null, code: string) {
  if (!form) return;
  const data = new FormData(form);
  const tmp = document.createElement("form");
  tmp.method = "post";
  tmp.action = `/documents/preview/${encodeURIComponent(code)}`;
  tmp.target = "_blank";
  for (const name of ["subject", "body"]) {
    const input = document.createElement("textarea");
    input.name = name;
    input.value = String(data.get(name) ?? "");
    tmp.append(input);
  }
  tmp.hidden = true;
  document.body.append(tmp);
  tmp.submit();
  tmp.remove();
}

export function TemplateForm({ entityId, tpl }: { entityId: number; tpl: TemplateRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveTemplate, {});
  const err = (f: string) => fieldError(state, f);
  const box = useRef<HTMLDivElement>(null);
  // Tesler: a click inserts the variable where the cursor is, instead of retyping its exact syntax.
  const insert = (token: string) => {
    const area = box.current?.querySelector<HTMLTextAreaElement>('textarea[name="body"]');
    if (!area) return;
    const { selectionStart: a, selectionEnd: b, value } = area;
    area.value = value.slice(0, a) + token + value.slice(b);
    area.focus();
    area.setSelectionRange(a + token.length, a + token.length);
  };
  const vars: [string, string][] = [
    ...Object.entries(tpl.fields),
    ["entity.name", t("documents.fieldEntity")],
    ["today", t("documents.fieldToday")],
  ];
  return (
    <div ref={box} className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <ActionForm action={action} state={state} className="card flex flex-col gap-3 p-4" noValidate>
        <FormAlert state={state} />
        <input type="hidden" name="entity_id" value={entityId} />
        <input type="hidden" name="code" value={tpl.code} />
        <Field name="subject" label={t("documents.subject")} defaultValue={tpl.subject} error={err("subject")} />
        <TextArea
          name="body"
          label={t("documents.body")}
          required
          rows={16}
          className="font-mono"
          defaultValue={tpl.body}
          error={err("body")}
        />
        <div className="flex flex-wrap gap-2">
          <button type="submit" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("common.save")}
          </button>
          <button type="button" className="btn-secondary" onClick={(e) => openPreview(e.currentTarget.form, tpl.code)}>
            <Eye className="size-4" aria-hidden /> {t("documents.previewDraft")}
          </button>
        </div>
      </ActionForm>
      <aside className="card p-4 text-sm">
        <h2 className="mb-2 font-semibold">{t("documents.fields")}</h2>
        <p className="mb-2 text-xs text-muted">{t("documents.clickToInsert")}</p>
        <ul className="mb-4 space-y-1">
          {vars.map(([f, label]) => (
            <li key={f}>
              <button
                type="button"
                onClick={() => insert(`{{ ${f} }}`)}
                className="w-full rounded px-1.5 py-1 text-start hover:bg-brand-subtle"
              >
                <code className="text-xs">{`{{ ${f} }}`}</code> — {label}
              </button>
            </li>
          ))}
        </ul>
        {tpl.customised && (
          <form
            action={resetTemplate}
            onSubmit={(e) => {
              if (!window.confirm(t("documents.resetConfirm"))) e.preventDefault();
            }}
          >
            <input type="hidden" name="entity_id" value={entityId} />
            <input type="hidden" name="code" value={tpl.code} />
            <button type="submit" className="btn-secondary">
              <RotateCcw className="size-4" aria-hidden /> {t("documents.reset")}
            </button>
          </form>
        )}
      </aside>
    </div>
  );
}
