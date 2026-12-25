"use client";

import { useActionState } from "react";
import { Pencil, Plus, Save, Upload, UserCog } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";
import { Picker } from "@/components/picker";

import { importSkill, saveEditors, saveSkill } from "./actions";

export type SkillRow = {
  id: number | null;
  kind: "system" | "personal" | "shared";
  scope?: "personal" | "shared";
  name: string;
  description: string;
  content: string;
  is_active: boolean;
  imported_from?: string;
  owner: { id: number; name: string } | null;
  is_owner: boolean;
  can_edit: boolean;
  editors: { id: number; name: string }[];
  updated_at?: string;
  updated_by?: string | null;
};

const scopes = (sharing: boolean) => [
  { value: "personal", label: "Personnel (vous seul)" },
  ...(sharing ? [{ value: "shared", label: "Partagé avec l'organisation" }] : []),
];

/** Write a skill (no `skill`) or change one. Visibility is offered to the owner only. */
export function SkillDialog({ entityId, skill, sharing }: { entityId: number; skill?: SkillRow; sharing: boolean }) {
  const [state, action, pending] = useActionState<FormState, FormData>(saveSkill, {});
  const err = (f: string) => fieldError(state, f);
  const key = skill ? `s${skill.id}-` : "new-skill-";
  return (
    <FormDialog
      tone={skill ? "secondary" : "primary"}
      done={state.ok}
      label={
        skill ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">Modifier {skill.name}</span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> Écrire un skill
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        {skill && <input type="hidden" name="id" value={skill.id ?? ""} />}
        <Field
          name="name"
          id={`${key}name`}
          label="Nom"
          required
          hint="Court, sans espace : relance-fournisseur"
          defaultValue={skill?.name}
          error={err("name")}
        />
        {(!skill || skill.is_owner) && (
          <Select
            name="scope"
            label="Visibilité"
            defaultValue={skill?.scope ?? "personal"}
            error={err("scope")}
            options={scopes(sharing)}
          />
        )}
        <Field
          name="description"
          id={`${key}description`}
          label="Quand l'utiliser"
          required
          className="sm:col-span-2"
          hint="Une ligne : l'assistant choisit le skill d'après elle."
          defaultValue={skill?.description}
          error={err("description")}
        />
        <TextArea
          name="content"
          label="Instructions (Markdown)"
          required
          rows={14}
          className="sm:col-span-2 font-mono"
          defaultValue={skill?.content}
          error={err("content")}
        />
        {skill && (
          <label className="flex items-center gap-2 text-sm sm:col-span-2">
            <input type="hidden" name="is_active_shown" value="1" />
            <input
              type="checkbox"
              name="is_active"
              defaultChecked={skill.is_active}
              className="size-4 accent-primary-600"
            />
            Actif (proposé à l&apos;assistant)
          </label>
        )}
        <div className="flex justify-end sm:col-span-2">
          <button type="submit" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> Enregistrer
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}

/** Import a SKILL.md or any Markdown file. */
export function ImportDialog({ entityId, sharing }: { entityId: number; sharing: boolean }) {
  const [state, action, pending] = useActionState<FormState, FormData>(importSkill, {});
  return (
    <FormDialog
      tone="secondary"
      done={state.ok}
      label={
        <>
          <Upload className="size-4" aria-hidden /> Importer
        </>
      }
    >
      <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
        <FormAlert state={state} />
        <input type="hidden" name="entity_id" value={entityId} />
        <p className="text-sm text-muted">
          Un fichier <code>.md</code> (par exemple un <code>SKILL.md</code>). Son en-tête <code>name:</code> et{" "}
          <code>description:</code> donne le nom et l&apos;usage ; sinon ils sont tirés du titre et du premier
          paragraphe.
        </p>
        <div className="flex flex-col gap-1">
          <label htmlFor="skill-file" className="text-sm font-medium">
            Fichier
          </label>
          <input id="skill-file" type="file" name="file" accept=".md,.markdown,.txt" className="text-sm" />
          {fieldError(state, "file") && <p className="text-xs text-danger-text">{fieldError(state, "file")}</p>}
        </div>
        <Select name="scope" label="Visibilité" defaultValue="personal" options={scopes(sharing)} />
        <div className="flex justify-end">
          <button type="submit" className="btn-primary" disabled={pending}>
            <Upload className="size-4" aria-hidden /> Importer
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}

/** The owner of a shared skill chooses who else may change it. */
export function EditorsDialog({ entityId, skill }: { entityId: number; skill: SkillRow }) {
  const [state, action, pending] = useActionState<FormState, FormData>(saveEditors, {});
  return (
    <FormDialog
      tone="secondary"
      done={state.ok}
      label={
        <>
          <UserCog className="size-4" aria-hidden />
          <span className="sr-only">Droits de modification de {skill.name}</span>
        </>
      }
    >
      <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
        <FormAlert state={state} />
        <input type="hidden" name="id" value={skill.id ?? ""} />
        <p className="text-sm text-muted">
          Tout le monde voit et utilise ce skill. Seules les personnes choisies ici peuvent aussi le modifier ; vous
          seul pouvez changer sa visibilité ou le supprimer.
        </p>
        <Picker
          name="user_ids"
          multiple
          label="Peuvent le modifier"
          options={skill.editors.map((e) => ({ value: e.id, label: e.name }))}
          defaultValue={skill.editors.map((e) => String(e.id))}
          source={{ endpoint: "me/colleagues", labelField: "name", entity: entityId }}
        />
        {fieldError(state, "editors") && <p className="text-xs text-danger-text">{fieldError(state, "editors")}</p>}
        <div className="flex justify-end">
          <button type="submit" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> Enregistrer
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}
