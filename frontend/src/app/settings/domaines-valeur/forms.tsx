"use client";

import { useActionState } from "react";
import { Eye, EyeOff, Pencil, Plus, Trash2 } from "lucide-react";

import { ActionForm, Field, FormAlert, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";

import { deleteValue, saveValue, toggleValue } from "./actions";

export type ValueRow = {
  id: string;
  code: string;
  label: string;
  order: number;
  is_active: boolean;
  is_system: boolean;
};

/** Add (no `value`) or edit a value of the list, in a dialog. */
export function ValueDialog({ listKey, entityId, value }: { listKey: string; entityId: number; value?: ValueRow }) {
  const [state, action] = useActionState<FormState, FormData>(saveValue, {});
  const k = value ? `v${value.id}-` : "new-value-";
  return (
    <FormDialog
      tone={value ? "secondary" : "primary"}
      done={state.ok}
      label={
        value ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">Modifier {value.label}</span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> Ajouter une valeur
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="key" value={listKey} />
        <input type="hidden" name="entity_id" value={entityId} />
        {value && <input type="hidden" name="id" value={value.id} />}
        <Field
          name="code"
          id={`${k}code`}
          label="Code"
          required
          defaultValue={value?.code}
          disabled={!!value}
          hint={value ? "Le code ne change plus une fois créé." : "Lettres, chiffres et tirets, ex. cdi"}
          error={fieldError(state, "code")}
        />
        <Field
          name="label"
          id={`${k}label`}
          label="Libellé"
          required
          defaultValue={value?.label}
          error={fieldError(state, "label") ?? fieldError(state, "name")}
        />
        <Field
          name="order"
          id={`${k}order`}
          label="Ordre d'affichage"
          type="number"
          min={0}
          defaultValue={value?.order ?? 0}
        />
        <div className="sm:col-span-2">
          <button type="submit" className="btn-primary">
            Enregistrer
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}

function Hidden({ listKey, entityId, id }: { listKey: string; entityId: number; id: string }) {
  return (
    <>
      <input type="hidden" name="key" value={listKey} />
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="id" value={id} />
    </>
  );
}

/** Deactivate / reactivate, and delete when the value is not delivered by the pack. */
export function ValueButtons({ listKey, entityId, value }: { listKey: string; entityId: number; value: ValueRow }) {
  const [toggled, toggle] = useActionState<FormState, FormData>(toggleValue, {});
  const [deleted, remove] = useActionState<FormState, FormData>(deleteValue, {});
  const error = toggled.error ?? deleted.error;
  return (
    <div className="flex items-center justify-end gap-1">
      <form action={toggle}>
        <Hidden listKey={listKey} entityId={entityId} id={value.id} />
        <input type="hidden" name="is_active" value={value.is_active ? "false" : "true"} />
        <button type="submit" className="btn-secondary" title={value.is_active ? "Désactiver" : "Réactiver"}>
          {value.is_active ? <EyeOff className="size-4" aria-hidden /> : <Eye className="size-4" aria-hidden />}
          <span className="sr-only">
            {value.is_active ? "Désactiver" : "Réactiver"} {value.label}
          </span>
        </button>
      </form>
      {!value.is_system && (
        <form
          action={remove}
          onSubmit={(e) => {
            if (!confirm(`Supprimer « ${value.label} » ?`)) e.preventDefault();
          }}
        >
          <Hidden listKey={listKey} entityId={entityId} id={value.id} />
          <button type="submit" className="btn-secondary" title="Supprimer">
            <Trash2 className="size-4" aria-hidden />
            <span className="sr-only">Supprimer {value.label}</span>
          </button>
        </form>
      )}
      {error && (
        <span role="alert" className="text-xs text-red-600">
          {error}
        </span>
      )}
    </div>
  );
}
