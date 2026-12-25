"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { Save, TriangleAlert } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ContactRow } from "@/lib/api";

import { createContact, updateContact } from "../actions";

/** A01 create (with the A02 duplicate check) or, with `contact`, A03 edit. */
export function ContactForm({
  entityId,
  entityCountry,
  companies,
  back,
  contact,
}: {
  entityId: number;
  entityCountry: string;
  companies: ContactRow[];
  back?: string;
  contact?: ContactRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(contact ? updateContact : createContact, {});
  const [kind, setKind] = useState<"person" | "company">(contact?.kind ?? "company");
  const err = (f: string) => fieldError(state, f);
  const cancel = contact ? `/contacts/${contact.id}` : (back ?? "/contacts");

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <h1 className="text-2xl font-medium">
        {contact ? t("contacts.edit.title", { name: contact.name }) : t("contacts.form.title")}
      </h1>

      {state.candidates?.length ? (
        <div role="alert" className="rounded-md border border-warning/40 bg-warning-subtle p-4 dark:bg-warning/15">
          <p className="mb-2 flex items-center gap-2 font-medium text-warning-text dark:text-amber-300">
            <TriangleAlert className="size-4" aria-hidden /> {state.error}
          </p>
          <ul className="mb-3 divide-y divide-line rounded-md border border-line bg-surface">
            {state.candidates.map((c) => (
              <li key={c.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
                <span className="font-medium">{c.name}</span>
                <span className="text-muted">{c.detail}</span>
                <Link href={back ?? `/contacts/${c.id}`} className="ms-auto text-brand hover:underline">
                  {t("contacts.duplicates.use")}
                </Link>
              </li>
            ))}
          </ul>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" name="allow_duplicate" className="size-4 accent-primary-600" />
            {t("contacts.duplicates.confirm")}
          </label>
        </div>
      ) : (
        <FormAlert state={state} />
      )}

      {contact ? (
        <input type="hidden" name="id" value={contact.id} />
      ) : (
        <input type="hidden" name="entity_id" value={entityId} />
      )}
      {back && <input type="hidden" name="back" value={back} />}

      <fieldset>
        <legend className="mb-2 text-sm font-medium">{t("contacts.form.type")}</legend>
        {contact ? (
          <p className="text-sm">
            {t(`contacts.kind.${contact.kind}`)} <span className="text-muted">— {t("contacts.edit.kindLocked")}</span>
          </p>
        ) : (
          <div className="flex gap-2">
            {(["company", "person"] as const).map((v) => (
              <label
                key={v}
                className="flex cursor-pointer items-center gap-2 rounded-md border border-line px-3 py-1.5 has-checked:border-brand has-checked:bg-brand-subtle"
              >
                <input
                  type="radio"
                  name="kind"
                  value={v}
                  checked={kind === v}
                  onChange={() => setKind(v)}
                  className="accent-primary-600"
                />
                {t(`contacts.kind.${v}`)}
              </label>
            ))}
          </div>
        )}
      </fieldset>

      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field
          name="name"
          label={kind === "company" ? t("contacts.form.orgName") : t("contacts.form.fullName")}
          required
          className="sm:col-span-2"
          defaultValue={contact?.name}
          error={err("name")}
        />
        {kind === "person" && (
          <>
            <Select
              name="company_id"
              label={t("contacts.form.organization")}
              placeholder={t("common.none")}
              defaultValue={contact?.company_id ?? ""}
              error={err("company_id")}
              options={companies.map((c) => ({ value: c.id, label: c.name }))}
            />
            <Field
              name="job_title"
              label={t("contacts.form.jobTitle")}
              defaultValue={contact?.job_title}
              error={err("job_title")}
            />
          </>
        )}
        <Field
          name="email"
          label={t("contacts.form.email")}
          type="email"
          autoComplete="off"
          defaultValue={contact?.email}
          error={err("email")}
        />
        <Field
          name="phone"
          label={t("contacts.form.phone")}
          type="tel"
          placeholder="+237 6 99 00 00 00"
          defaultValue={contact?.phone}
          error={err("phone")}
        />
        <Field
          name="address"
          label={t("contacts.form.address")}
          className="sm:col-span-2"
          defaultValue={contact?.address}
          error={err("address")}
        />
        <Field name="city" label={t("contacts.form.city")} defaultValue={contact?.city} error={err("city")} />
        <Field
          name="country"
          label={t("contacts.form.country")}
          maxLength={2}
          defaultValue={contact?.country ?? entityCountry}
          error={err("country")}
        />
        <Field
          name="tags"
          label={t("contacts.form.tags")}
          hint={t("contacts.form.tagsHint")}
          className="sm:col-span-2"
          defaultValue={contact?.tags.join(", ")}
          error={err("tags")}
        />
        <TextArea
          name="notes"
          label={t("contacts.form.notes")}
          className="sm:col-span-2"
          defaultValue={contact?.notes}
          error={err("notes")}
        />
      </div>

      <div className="flex justify-end gap-2">
        <Link href={cancel} className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("common.saving") : t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
