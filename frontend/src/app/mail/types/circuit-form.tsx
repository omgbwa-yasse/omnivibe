"use client";

import { useActionState } from "react";
import { Pencil, Plus, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";
import { useT } from "@/i18n/client";
import type { MailCircuitRow } from "@/lib/api";

import { saveCircuit } from "../actions";

/** Create (no `circuit`) or edit a mail type and the Workflows circuit it follows, in a dialog. */
export function CircuitDialog({
  entityId,
  workflows,
  circuit,
}: {
  entityId: number;
  workflows: { id: number; name: string; steps: number }[];
  circuit?: MailCircuitRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveCircuit, {});
  const err = (f: string) => fieldError(state, f);
  const key = circuit ? `c${circuit.id}-` : "new-circuit-";
  return (
    <FormDialog
      tone={circuit ? "secondary" : "primary"}
      done={state.ok}
      label={
        circuit ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">
              {t("common.edit", { defaultValue: "Modifier" })} {circuit.name}
            </span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> {t("mail.circuit.add", { defaultValue: "Nouveau type" })}
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        {circuit && <input type="hidden" name="id" value={circuit.id} />}
        <Field
          name="code"
          id={`${key}code`}
          label={t("mail.circuit.code", { defaultValue: "Code" })}
          required
          defaultValue={circuit?.code}
          error={err("code")}
        />
        <Field
          name="name"
          id={`${key}name`}
          label={t("mail.circuit.name", { defaultValue: "Type" })}
          required
          defaultValue={circuit?.name}
          error={err("name")}
        />
        <Select
          name="direction"
          label={t("mail.circuit.direction", { defaultValue: "Sens" })}
          defaultValue={circuit?.direction ?? "in"}
          error={err("direction")}
          options={[
            { value: "in", label: t("mail.direction.in") },
            { value: "out", label: t("mail.direction.out") },
            { value: "", label: t("mail.circuit.both", { defaultValue: "Arrivée et départ" }) },
          ]}
        />
        <Select
          name="workflow_id"
          label={t("mail.circuit.workflow", { defaultValue: "Circuit (Workflows)" })}
          required
          defaultValue={circuit?.workflow_id ? String(circuit.workflow_id) : ""}
          error={err("workflow")}
          options={[
            { value: "", label: "—" },
            ...workflows.map((w) => ({ value: w.id, label: `${w.name} — ${w.steps} étape(s)` })),
          ]}
        />
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input
            type="checkbox"
            name="close_mail_when_done"
            defaultChecked={circuit?.close_mail_when_done ?? true}
            className="size-4 accent-primary-600"
          />
          {t("mail.circuit.closeWhenDone", { defaultValue: "Clôturer le courrier quand le circuit aboutit" })}
        </label>
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input
            type="checkbox"
            name="is_active"
            defaultChecked={circuit?.is_active ?? true}
            className="size-4 accent-primary-600"
          />
          {t("common.active", { defaultValue: "Actif" })}
        </label>
        <div className="flex justify-end sm:col-span-2">
          <button type="submit" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("common.save")}
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}
