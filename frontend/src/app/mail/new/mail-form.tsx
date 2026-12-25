"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { Save, UserPlus } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ContactRow, EntityRow, MailCircuitRow, MailRow, UnitRow } from "@/lib/api";
import { MAIL_CHANNELS } from "@/lib/labels";

import { registerMail } from "../actions";

/** Register form (A01, A02); with `replyTo`, the answer form (A07): correspondent and direction are inherited. */
export function MailForm({
  entity,
  contacts,
  units,
  circuits = [],
  replyTo,
  today,
  correspondentId,
}: {
  entity: EntityRow;
  contacts: ContactRow[];
  units: UnitRow[];
  /** Mail types (add-on « Routing workflow »): the chosen one starts its circuit at registration. */
  circuits?: MailCircuitRow[];
  replyTo: MailRow | null;
  today: string;
  /** Pre-selected correspondent (opened from a contact's file). */
  correspondentId?: string;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(registerMail, {});
  const [digital, setDigital] = useState(false);
  const [direction, setDirection] = useState<string>("in");
  const err = (f: string) => fieldError(state, f);
  const channels = MAIL_CHANNELS.map((c) => ({ value: c, label: t(`mail.channel.${c}`) }));

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <div>
        <h1 className="mb-1 text-2xl font-medium">
          {replyTo ? t("mail.form.titleReply", { number: replyTo.number }) : t("mail.form.titleNew")}
        </h1>
        <p className="text-muted">
          {replyTo
            ? t("mail.form.replyIntro", { name: replyTo.correspondent_name })
            : t("mail.form.intro", { entity: entity.name })}
        </p>
      </div>
      <FormAlert state={state} />

      {replyTo ? (
        <input type="hidden" name="reply_to" value={replyTo.id} />
      ) : (
        <>
          <input type="hidden" name="entity_id" value={entity.id} />
          <fieldset>
            <legend className="mb-2 text-sm font-medium">
              {t("mail.directionLabel")}{" "}
              <span className="text-danger-text" aria-hidden>
                *
              </span>
            </legend>
            <div className="flex gap-2">
              {(["in", "out"] as const).map((v) => (
                <label
                  key={v}
                  className="flex cursor-pointer items-center gap-2 rounded-md border border-line px-3 py-1.5 has-checked:border-brand has-checked:bg-brand-subtle"
                >
                  <input
                    type="radio"
                    name="direction"
                    value={v}
                    defaultChecked={v === "in"}
                    onChange={() => setDirection(v)}
                    className="accent-primary-600"
                  />
                  {t(`mail.direction.${v}`)}
                </label>
              ))}
            </div>
            {err("direction") && <p className="mt-1 text-sm text-danger-text">{err("direction")}</p>}
          </fieldset>
        </>
      )}

      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field name="date" label={t("mail.form.date")} type="date" required defaultValue={today} error={err("date")} />
        {!replyTo && (
          <div>
            <Select
              picker
              name="correspondent_id"
              label={t("mail.form.correspondent")}
              required
              placeholder={t("mail.form.chooseContact")}
              defaultValue={correspondentId}
              error={err("correspondent_id")}
              options={contacts.map((c) => ({ value: c.id, label: c.name }))}
            />
            <Link
              href="/contacts/new?back=/mail/new"
              className="mt-1 inline-flex items-center gap-1 text-sm text-brand hover:underline"
            >
              <UserPlus className="size-3.5" aria-hidden /> {t("mail.form.newContact")}
            </Link>
          </div>
        )}
        <Field
          name="subject"
          label={t("mail.form.subject")}
          required
          className="sm:col-span-2"
          error={err("subject")}
          defaultValue={replyTo && !replyTo.masked ? `Re : ${replyTo.subject}` : undefined}
        />
        <Field
          name="their_reference"
          label={t("mail.form.theirReference")}
          error={err("their_reference")}
          defaultValue={replyTo?.their_reference || undefined}
        />
        <Select
          name="channel"
          label={t("mail.form.channel")}
          defaultValue="post"
          error={err("channel")}
          options={channels}
        />
        {!replyTo && (
          <>
            <Select
              name="priority"
              label={t("mail.form.priority")}
              defaultValue="normal"
              error={err("priority")}
              options={(["normal", "urgent"] as const).map((p) => ({ value: p, label: t(`mail.priority.${p}`) }))}
            />
            <label className="flex items-center gap-2 self-end pb-1.5 text-sm">
              <input type="checkbox" name="confidential" className="size-4 accent-primary-600" />{" "}
              {t("mail.form.confidential")}
            </label>
            <Select
              name="assigned_unit_id"
              label={t("mail.form.assignTo")}
              placeholder={t("common.notAssigned")}
              error={err("assigned_unit_id")}
              hint={t("mail.form.assignHint")}
              options={units.map((u) => ({ value: u.id, label: u.name }))}
            />
            <Field name="due_on" label={t("mail.form.due")} type="date" error={err("due_on")} />
          </>
        )}
        {!replyTo && circuits.length > 0 && (
          <Select
            name="circuit_id"
            label={t("mail.circuit.type", { defaultValue: "Type de courrier (circuit de traitement)" })}
            hint={t("mail.circuit.typeHint", {
              defaultValue: "Le courrier suivra ce circuit de bureau en bureau, avec un délai par étape.",
            })}
            className="sm:col-span-2"
            error={err("circuit_id")}
            options={[
              { value: "", label: t("mail.circuit.none", { defaultValue: "Aucun circuit" }) },
              ...circuits
                .filter((c) => !c.direction || !direction || c.direction === direction)
                .map((c) => ({ value: c.id, label: `${c.name} — ${c.steps} étape(s)` })),
            ]}
          />
        )}
        <TextArea name="summary" label={t("mail.form.summary")} className="sm:col-span-2" error={err("summary")} />
        {/* Paper only, or with a digital copy (scan, e-mail, file) attached to the mail's record. */}
        <div className="flex flex-col gap-2 sm:col-span-2">
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              name="has_digital_copy"
              checked={digital}
              onChange={(e) => setDigital(e.currentTarget.checked)}
              className="size-4 accent-primary-600"
            />
            {t("mail.form.digital", { defaultValue: "Pièce jointe numérique" })}
          </label>
          {digital && (
            <div className="flex flex-col gap-1">
              <label htmlFor="mail-files" className="text-sm font-medium">
                {t("mail.form.files", { defaultValue: "Fichiers (scan, e-mail, document)" })}
              </label>
              <input id="mail-files" type="file" name="files" multiple className="text-sm" />
              {err("files") && <p className="text-xs text-danger-text">{err("files")}</p>}
            </div>
          )}
        </div>
      </div>

      <div className="flex justify-end gap-2">
        <Link href={replyTo ? `/mail/${replyTo.id}` : "/mail"} className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("mail.form.submitting") : t("mail.form.submit")}
        </button>
      </div>
    </ActionForm>
  );
}
