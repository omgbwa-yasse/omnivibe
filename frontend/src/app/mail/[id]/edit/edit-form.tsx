"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ContactRow, MailRow } from "@/lib/api";
import { MAIL_CHANNELS } from "@/lib/labels";

import { updateMail } from "../../actions";

export function EditForm({ mail, contacts }: { mail: MailRow; contacts: ContactRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(updateMail, {});
  const err = (f: string) => fieldError(state, f);

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <div>
        <h1 className="mb-1 text-2xl font-medium">{t("mail.edit.title", { number: mail.number })}</h1>
        <p className="text-muted">{t("mail.edit.intro")}</p>
      </div>
      <FormAlert state={state} />
      <input type="hidden" name="id" value={mail.id} />
      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field
          name="subject"
          label={t("mail.form.subject")}
          required
          className="sm:col-span-2"
          error={err("subject")}
          defaultValue={mail.masked ? "" : mail.subject}
        />
        <Select
          picker
          name="correspondent_id"
          label={t("mail.form.correspondent")}
          required
          error={err("correspondent_id")}
          defaultValue={mail.correspondent_id}
          options={contacts.map((c) => ({ value: c.id, label: c.name }))}
        />
        <Field
          name="their_reference"
          label={t("mail.form.theirReference")}
          defaultValue={mail.their_reference}
          error={err("their_reference")}
        />
        <Select
          name="channel"
          label={t("mail.form.channel")}
          defaultValue={mail.channel}
          error={err("channel")}
          options={MAIL_CHANNELS.map((c) => ({ value: c, label: t(`mail.channel.${c}`) }))}
        />
        <Select
          name="priority"
          label={t("mail.form.priority")}
          defaultValue={mail.priority}
          error={err("priority")}
          options={(["normal", "urgent"] as const).map((p) => ({ value: p, label: t(`mail.priority.${p}`) }))}
        />
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            name="confidential"
            defaultChecked={mail.confidential}
            className="size-4 accent-primary-600"
          />{" "}
          {t("mail.form.confidential")}
        </label>
        <TextArea
          name="summary"
          label={t("mail.form.summary")}
          className="sm:col-span-2"
          defaultValue={mail.masked ? "" : mail.summary}
          error={err("summary")}
        />
      </div>
      <div className="flex justify-end gap-2">
        <Link href={`/mail/${mail.id}`} className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("common.saving") : t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
