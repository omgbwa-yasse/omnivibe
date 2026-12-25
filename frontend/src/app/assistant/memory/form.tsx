"use client";

import { useActionState } from "react";
import { Plus } from "lucide-react";

import { ActionForm, Field, FormAlert, fieldError, type FormState } from "@/components/form";

import { addMemory } from "./actions";

export function MemoryForm({ entityId, lang }: { entityId: number; lang: string }) {
  const en = lang === "en";
  const [state, action, pending] = useActionState<FormState, FormData>(addMemory, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="category" label={en ? "Category" : "Catégorie"} required error={err("category")} />
      <Field name="title" label={en ? "Title" : "Titre"} required error={err("title")} />
      <div className="sm:col-span-2">
        <Field
          name="content"
          label={en ? "What the AI should remember" : "Ce que l'IA doit retenir"}
          required
          hint={
            en
              ? "Never a password, card or bank number: they are refused."
              : "Jamais de mot de passe, de numéro de carte ou de compte : ils sont refusés."
          }
          error={err("content") ?? err("text")}
        />
      </div>
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {en ? "Remember" : "Mémoriser"}
        </button>
      </div>
    </ActionForm>
  );
}
