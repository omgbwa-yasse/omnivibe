"use client";

import { useActionState } from "react";
import { Archive, ArchiveRestore, Combine } from "lucide-react";

import { ActionForm, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ContactRow } from "@/lib/api";

import { contactTransition } from "../actions";

/** A04 archive, A05 restore, A06 merge — only the actions listed by the API are shown. */
export function ContactActionPanel({ contact, mergeable }: { contact: ContactRow; mergeable: ContactRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(contactTransition, {});
  const can = (a: string) => contact.allowed_actions?.includes(a as never);
  const err = (f: string) => fieldError(state, f);

  if (!can("archive") && !can("restore") && !can("merge")) {
    return (
      <div className="flex flex-col gap-3">
        <FormAlert state={state} />
        <p className="text-sm text-muted">{t("contacts.actions.none")}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {(can("archive") || can("restore")) && (
        <ActionForm action={action} state={state} noValidate>
          <input type="hidden" name="id" value={contact.id} />
          {can("archive") && (
            <button
              type="submit"
              name="action"
              value="archive"
              className="btn-secondary w-full justify-center"
              disabled={pending}
            >
              <Archive className="size-4" aria-hidden /> {t("contacts.actions.archive")}
            </button>
          )}
          {can("restore") && (
            <button
              type="submit"
              name="action"
              value="restore"
              className="btn-primary w-full justify-center"
              disabled={pending}
            >
              <ArchiveRestore className="size-4" aria-hidden /> {t("contacts.actions.restore")}
            </button>
          )}
        </ActionForm>
      )}
      {can("merge") && mergeable.length > 0 && (
        <details className="border-t border-line pt-4 first:border-0 first:pt-0">
          <summary className="cursor-pointer text-sm font-medium text-muted hover:text-fg">
            {t("contacts.actions.merge")}
          </summary>
          <ActionForm
            action={action}
            state={state}
            className="mt-3 flex flex-col gap-3"
            noValidate
            onSubmitCapture={(e) => {
              const id = new FormData(e.currentTarget).get("absorbed_id");
              const other = mergeable.find((m) => String(m.id) === String(id));
              if (other && !window.confirm(t("contacts.actions.mergeAsk", { other: other.name, kept: contact.name })))
                e.preventDefault();
            }}
          >
            <input type="hidden" name="id" value={contact.id} />
            <input type="hidden" name="action" value="merge" />
            <Select
              name="absorbed_id"
              label={t("contacts.actions.mergeWith")}
              required
              placeholder="—"
              hint={t("contacts.actions.mergeHint")}
              error={err("absorbed") ?? err("absorbed_id")}
              options={mergeable.map((c) => ({ value: c.id, label: [c.name, c.city].filter(Boolean).join(" — ") }))}
            />
            <button type="submit" className="btn-secondary justify-center" disabled={pending}>
              <Combine className="size-4" aria-hidden /> {t("contacts.actions.mergeConfirm")}
            </button>
          </ActionForm>
        </details>
      )}
    </div>
  );
}
