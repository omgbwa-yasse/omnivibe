"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { DialogSlot } from "@/components/dialog-slot";
import { useT } from "@/i18n/client";
import type { Member } from "@/lib/api";
import type { TicketDetail } from "@/lib/helpdesk";

import { ticketAction } from "../../actions";

/** Only the actions listed by the API are shown (docs/05-etats.md); Django re-checks each one. */
export function TicketPanel({ ticket, members }: { ticket: TicketDetail; members: Member[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(ticketAction, {});
  const can = (a: string) => ticket.allowed_actions.includes(a as never);
  const section = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";
  if (ticket.allowed_actions.length === 0) return <p className="text-sm text-muted">{t("helpdesk.noAction")}</p>;
  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {can("comment") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={ticket.id} act="comments" />
          <TextArea name="body" rows={3} label={t("helpdesk.form.message")} error={fieldError(state, "body")} />
          {can("comment_internal") && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" name="internal" /> {t("helpdesk.form.internal")}
            </label>
          )}
          <button type="submit" className="btn-primary justify-center" disabled={pending}>
            {t("helpdesk.actions.send")}
          </button>
        </ActionForm>
      )}
      {(can("start") || can("resume")) && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <input type="hidden" name="id" value={ticket.id} />
          {(["start", "resume"] as const).filter(can).map((a) => (
            <button
              key={a}
              type="submit"
              name="action"
              value={a}
              className="btn-primary justify-center"
              disabled={pending}
            >
              {t(`helpdesk.actions.${a}`)}
            </button>
          ))}
        </ActionForm>
      )}
      {can("assign") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={ticket.id} act="assign" />
          <Select
            picker
            name="assignee_id"
            label={t("helpdesk.agent")}
            placeholder="—"
            defaultValue={ticket.assignee_id ?? ""}
            options={members.map((m) => ({ value: m.id, label: m.name }))}
            error={fieldError(state, "assignee_id")}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("helpdesk.actions.assign")}
          </button>
        </ActionForm>
      )}
      {(["resolve", "wait", "reopen", "cancel"] as const).some(can) && (
        <div className={`${section} flex-row flex-wrap`}>
          {(["resolve", "wait", "reopen", "cancel"] as const).filter(can).map((a) => (
            <DialogSlot
              key={a}
              label={t(`helpdesk.actions.${a}`)}
              icon={false}
              tone={a === "resolve" ? "primary" : "secondary"}
            >
              <ActionForm
                action={action}
                state={state}
                className="flex flex-col gap-3"
                noValidate
                onSubmitCapture={(e) => {
                  if (a === "cancel" && !window.confirm(t("helpdesk.cancelConfirm", { number: ticket.number })))
                    e.preventDefault();
                }}
              >
                <FormAlert state={state} />
                <Hidden id={ticket.id} act={a} />
                <Field
                  id={`text-${a}`}
                  name="text"
                  required
                  label={t(`helpdesk.form.text.${a}`)}
                  error={fieldError(state, "text")}
                />
                <button
                  type="submit"
                  className={`${a === "resolve" ? "btn-primary" : "btn-secondary"} justify-center ${a === "cancel" ? "text-danger" : ""}`}
                  disabled={pending}
                >
                  {t(`helpdesk.actions.${a}`)}
                </button>
              </ActionForm>
            </DialogSlot>
          ))}
        </div>
      )}
      {can("close") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={ticket.id} act="close" />
          <Select
            name="satisfaction"
            label={t("helpdesk.form.satisfaction")}
            placeholder="—"
            options={[5, 4, 3, 2, 1].map((n) => ({ value: n, label: "★".repeat(n) }))}
            error={fieldError(state, "satisfaction")}
          />
          <button type="submit" className="btn-primary justify-center" disabled={pending}>
            {t("helpdesk.actions.close")}
          </button>
        </ActionForm>
      )}
    </div>
  );
}

function Hidden({ id, act }: { id: string; act: string }) {
  return (
    <>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="action" value={act} />
    </>
  );
}
