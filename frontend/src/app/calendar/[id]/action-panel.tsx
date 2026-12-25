"use client";

import { useActionState } from "react";
import { BellRing, Check, CircleCheck, CircleHelp, CircleX, XCircle } from "lucide-react";

import { ActionForm, FormAlert, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { EventDetail } from "@/lib/api";

import { eventTransition } from "../actions";

const REMINDER_CHOICES = [0, 5, 10, 15, 30, 60, 120, 1440, 2880];

/** A06 answer, confirm, A09 cancel, F08.2 my reminders — only what the API allows is shown. */
export function EventActionPanel({ event }: { event: EventDetail }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(eventTransition, {});
  const can = (a: string) => event.allowed_actions.includes(a as never);
  const err = (f: string) => fieldError(state, f);
  const involved = can("answer") || can("update") || event.my_response !== null;

  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {event.allowed_actions.length === 0 && !involved && (
        <p className="text-sm text-muted">{t("calendar.actions.none")}</p>
      )}

      {can("answer") && (
        <ActionForm action={action} state={state} className="flex flex-col gap-2" noValidate>
          <input type="hidden" name="id" value={event.id} />
          <input type="hidden" name="action" value="answer" />
          <p className="text-sm">
            {t("calendar.yourAnswer")}{" "}
            <span className="font-medium">{t(`calendar.response.${event.my_response ?? "invited"}`)}</span>
          </p>
          <TextArea name="comment" label={t("calendar.comment")} rows={2} maxLength={500} />
          <div className="grid grid-cols-3 gap-1">
            <button
              type="submit"
              name="response"
              value="accepted"
              className="btn-secondary justify-center px-1"
              disabled={pending}
            >
              <CircleCheck className="size-4 text-success-text" aria-hidden /> {t("calendar.answer.accept")}
            </button>
            <button
              type="submit"
              name="response"
              value="tentative"
              className="btn-secondary justify-center px-1"
              disabled={pending}
            >
              <CircleHelp className="size-4 text-warning-text" aria-hidden /> {t("calendar.answer.tentative")}
            </button>
            <button
              type="submit"
              name="response"
              value="declined"
              className="btn-secondary justify-center px-1"
              disabled={pending}
            >
              <CircleX className="size-4 text-danger-text" aria-hidden /> {t("calendar.answer.decline")}
            </button>
          </div>
        </ActionForm>
      )}

      {can("confirm") && (
        <ActionForm action={action} state={state} noValidate>
          <input type="hidden" name="id" value={event.id} />
          <button
            type="submit"
            name="action"
            value="confirm"
            className="btn-primary w-full justify-center"
            disabled={pending}
          >
            <Check className="size-4" aria-hidden /> {t("calendar.actions.confirm")}
          </button>
        </ActionForm>
      )}

      {event.status !== "cancelled" && (can("update") || event.my_response !== null) && (
        <ActionForm action={action} state={state} className="flex flex-col gap-2 border-t border-line pt-4" noValidate>
          <input type="hidden" name="id" value={event.id} />
          <input type="hidden" name="action" value="reminders" />
          <fieldset>
            <legend className="mb-1 flex items-center gap-1 text-sm font-medium">
              <BellRing className="size-4" aria-hidden /> {t("calendar.form.reminders")}
            </legend>
            {err("reminders") && <p className="text-sm text-danger-text">{err("reminders")}</p>}
            <div className="grid grid-cols-2 gap-1 text-sm">
              {REMINDER_CHOICES.map((m) => (
                <label key={m} className="flex items-center gap-2">
                  <input type="checkbox" name="minutes" value={m} defaultChecked={event.my_reminders.includes(m)} />
                  {t("calendar.minutesBefore", { count: m })}
                </label>
              ))}
            </div>
          </fieldset>
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("calendar.actions.saveReminders")}
          </button>
        </ActionForm>
      )}

      {can("cancel") && (
        <details className="border-t border-line pt-4">
          <summary className="cursor-pointer text-sm font-medium text-danger-text">
            {t("calendar.actions.cancel")}
          </summary>
          <ActionForm
            action={action}
            state={state}
            className="mt-2 flex flex-col gap-2"
            noValidate
            onSubmitCapture={(e) => {
              if (!window.confirm(t("calendar.actions.cancelConfirm", { title: event.title }))) e.preventDefault();
            }}
          >
            <input type="hidden" name="id" value={event.id} />
            <input type="hidden" name="action" value="cancel" />
            <TextArea
              name="reason"
              label={t("calendar.reason")}
              required
              rows={2}
              maxLength={500}
              error={err("reason")}
            />
            <button type="submit" className="btn-secondary justify-center text-danger-text" disabled={pending}>
              <XCircle className="size-4" aria-hidden /> {t("calendar.actions.confirmCancel")}
            </button>
          </ActionForm>
        </details>
      )}
    </div>
  );
}
