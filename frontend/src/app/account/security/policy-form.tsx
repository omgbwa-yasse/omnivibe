"use client";

import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, FormAlert, Select } from "@/components/form";
import { useT } from "@/i18n/client";

import { savePolicy, type SecurityState } from "./actions";

export type Policy = {
  can_edit: boolean;
  choices: { value: string; label: string }[];
  organisations: { id: number; name: string; two_factor_policy: string }[];
};

/** Who must use two-factor authentication, per organisation. */
export function PolicyForm({ policy }: { policy: Policy }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<SecurityState, FormData>(savePolicy, {});
  return (
    <section className="card flex flex-col gap-3 p-4" aria-labelledby="pol">
      <h2 id="pol" className="font-semibold">
        {t("security.policy")}
      </h2>
      <FormAlert state={state} />
      {policy.organisations.map((o) => (
        <ActionForm key={o.id} action={action} state={state} className="flex flex-wrap items-end gap-2">
          <input type="hidden" name="organisation" value={o.id} />
          <Select
            id={`pol-${o.id}`}
            name="two_factor_policy"
            label={o.name}
            defaultValue={o.two_factor_policy}
            options={policy.choices}
          />
          <button type="submit" className="btn-secondary" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("common.save")}
          </button>
        </ActionForm>
      ))}
    </section>
  );
}
