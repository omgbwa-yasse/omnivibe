"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";

import { delegateArea } from "./actions";

type Option = { value: string; label: string };

export function DelegateForm({
  association,
  members,
  areas,
  en,
}: {
  association: number;
  members: Option[];
  areas: Option[];
  en: boolean;
}) {
  const [state, action, pending] = useActionState<FormState, FormData>(delegateArea, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="association" value={association} />
      <Select
        name="member_id"
        label={en ? "Member" : "Adhérent"}
        required
        placeholder="—"
        options={members}
        error={fieldError(state, "member_id")}
      />
      <Select name="area" label={en ? "What they will manage" : "Ce qu’il gérera"} required options={areas} />
      <Field
        name="valid_until"
        type="date"
        label={en ? "Until (optional)" : "Jusqu’au (facultatif)"}
        error={fieldError(state, "valid_until")}
      />
      <button type="submit" className="btn-primary justify-center self-end px-6" disabled={pending}>
        {en ? "Delegate" : "Déléguer"}
      </button>
    </ActionForm>
  );
}
