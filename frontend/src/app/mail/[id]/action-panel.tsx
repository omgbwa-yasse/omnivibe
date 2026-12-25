"use client";

import { useActionState } from "react";
import { Archive, CalendarClock, CheckCheck, Play, Send } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { MailRow, UnitRow } from "@/lib/api";

import { transition } from "../actions";

/**
 * Processing panel. Only the actions listed by the API (`allowed_actions` = state diagram ∩
 * user's rights) are shown; Django re-checks every one of them anyway.
 */
export function ActionPanel({ mail, units }: { mail: MailRow; units: UnitRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(transition, {});
  const can = (a: string) => mail.allowed_actions?.includes(a as never);
  const err = (f: string) => fieldError(state, f);
  const shown = ["assign", "set_due_date", "start", "close", "dismiss"].filter(can);

  if (!shown.length) {
    // Keep the confirmation visible: after closing or filing, no action is left.
    return (
      <div className="flex flex-col gap-3">
        <FormAlert state={state} />
        <p className="text-sm text-muted">{t("mail.actions.none")}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />

      {(can("start") || can("close")) && (
        <ActionForm action={action} state={state} className="flex flex-col gap-2" noValidate>
          <input type="hidden" name="id" value={mail.id} />
          {can("start") && (
            <button type="submit" name="action" value="start" className="btn-primary justify-center" disabled={pending}>
              <Play className="size-4" aria-hidden /> {t("mail.actions.start")}
            </button>
          )}
          {can("close") && (
            <button
              type="submit"
              name="action"
              value="close"
              className="btn-primary justify-center"
              disabled={pending}
              onClick={(e) => {
                if (!window.confirm(t("mail.actions.closeConfirm", { number: mail.number }))) e.preventDefault();
              }}
            >
              <CheckCheck className="size-4" aria-hidden /> {t("mail.actions.close")}
            </button>
          )}
        </ActionForm>
      )}

      {can("assign") && (
        <ActionForm
          action={action}
          state={state}
          className="flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0"
          noValidate
        >
          <input type="hidden" name="id" value={mail.id} />
          <input type="hidden" name="action" value="assign" />
          <Select
            name="unit_id"
            label={t("mail.actions.unit")}
            required
            placeholder="—"
            error={err("assigned_unit") ?? err("unit_id")}
            defaultValue={mail.assigned_unit_id ?? ""}
            options={units.map((u) => ({ value: u.id, label: u.name }))}
          />
          <Field
            name="due_on"
            label={t("mail.actions.due")}
            type="date"
            defaultValue={mail.due_on ?? ""}
            error={err("due_on")}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            <Send className="size-4" aria-hidden />{" "}
            {mail.assigned_unit_id ? t("mail.actions.reassign") : t("mail.actions.assign")}
          </button>
        </ActionForm>
      )}

      {can("set_due_date") && !can("assign") && (
        <ActionForm
          action={action}
          state={state}
          className="flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0"
          noValidate
        >
          <input type="hidden" name="id" value={mail.id} />
          <input type="hidden" name="action" value="due-date" />
          <Field
            name="due_on"
            label={t("mail.actions.due")}
            type="date"
            defaultValue={mail.due_on ?? ""}
            error={err("due_on")}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            <CalendarClock className="size-4" aria-hidden /> {t("mail.actions.setDue")}
          </button>
        </ActionForm>
      )}

      {can("dismiss") && (
        <details className="border-t border-line pt-4 first:border-0 first:pt-0">
          <summary className="cursor-pointer text-sm font-medium text-muted hover:text-fg">
            {t("mail.actions.dismiss")}
          </summary>
          <ActionForm action={action} state={state} className="mt-3 flex flex-col gap-3" noValidate>
            <input type="hidden" name="id" value={mail.id} />
            <input type="hidden" name="action" value="dismiss" />
            <TextArea
              name="reason"
              label={t("mail.actions.reason")}
              required
              hint={t("mail.actions.reasonHint")}
              error={err("dismissal_reason")}
              rows={2}
            />
            <button type="submit" className="btn-secondary justify-center" disabled={pending}>
              <Archive className="size-4" aria-hidden /> {t("mail.actions.confirm")}
            </button>
          </ActionForm>
        </details>
      )}
    </div>
  );
}
