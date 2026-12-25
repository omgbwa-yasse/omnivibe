"use client";

import { useActionState, useState } from "react";
import { CopyPlus, Pencil, Plus, RefreshCw, Save, Trash2 } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";

import { assign, backfillSpace, checkSpace, deleteSpace, saveSpace, syncSpace, unassign } from "./actions";

export type ProviderInfo = {
  name: string;
  label: string;
  fields: { name: string; secret: boolean; required: boolean; kind: string; default: string }[];
};
export type SpaceRow = {
  id: number;
  name: string;
  provider: string;
  provider_label: string;
  installed: boolean;
  options: Record<string, string>;
  secrets_set: string[];
  is_default: boolean;
  is_active: boolean;
  last_check_ok: boolean | null;
  last_error: string;
  apps: string[];
  mirror_ids: number[];
  mirror_mode: "async" | "sync";
  mirror_of: string[];
  copies: { done: number; pending: number; failed: number };
};

/** Readable names of the provider settings. */
const FIELD_LABELS: Record<string, string> = {
  base_url: "Adresse du serveur",
  username: "Nom d'utilisateur",
  password: "Mot de passe",
  server: "Serveur (nom ou adresse IP du NAS)",
  share: "Dossier partagé",
  folder: "Sous-dossier",
  domain: "Domaine (facultatif)",
  port: "Port",
  encrypt: "Chiffrer les échanges (SMB 3)",
  bucket: "Bucket",
  region: "Région",
  endpoint_url: "Adresse du service (S3 compatible)",
  access_key: "Clé d'accès",
  secret_key: "Clé secrète",
};
const FIELD_HINTS: Record<string, Record<string, string>> = {
  smb: { server: "ex. nas1.entreprise.local ou 192.168.1.20", share: "ex. archives" },
  webdav: { base_url: "Synology : https://nas1.local:5006/archives · Nextcloud : …/remote.php/dav/files/omni/Archives" },
};
const label = (name: string) => FIELD_LABELS[name] ?? name;

/** Add (no `space`) or edit a storage space, in a dialog; the fields follow the chosen provider. */
export function SpaceDialog({
  entityId,
  providers,
  space,
  spaces = [],
}: {
  entityId: number;
  providers: ProviderInfo[];
  space?: SpaceRow;
  spaces?: SpaceRow[];
}) {
  const others = spaces.filter((s) => s.id !== space?.id && !s.mirror_ids.includes(space?.id ?? -1));
  const [state, action, pending] = useActionState<FormState, FormData>(saveSpace, {});
  const [provider, setProvider] = useState(space?.provider ?? providers[0]?.name ?? "local");
  const spec = providers.find((p) => p.name === provider);
  const key = space ? `s${space.id}-` : "new-space-";
  return (
    <FormDialog
      tone={space ? "secondary" : "primary"}
      done={state.ok}
      label={
        space ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">Modifier {space.name}</span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> Ajouter un espace
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        {space && <input type="hidden" name="id" value={space.id} />}
        <Field
          name="name"
          id={`${key}name`}
          label="Nom"
          required
          defaultValue={space?.name}
          error={fieldError(state, "name")}
        />
        <Select
          name="provider"
          id={`${key}provider`}
          label="Fournisseur"
          value={provider}
          onChange={(e) => setProvider(e.currentTarget.value)}
          options={providers.map((p) => ({ value: p.name, label: p.label }))}
          error={fieldError(state, "provider")}
        />
        {spec?.fields.map((f) =>
          f.kind === "checkbox" ? (
            <label key={f.name} className="flex items-center gap-2 self-end text-sm">
              <input
                type="checkbox"
                name={`opt:${f.name}`}
                defaultChecked={["on", "true", "1"].includes(space?.options[f.name] ?? f.default)}
                className="size-4"
              />
              {label(f.name)}
            </label>
          ) : f.secret ? (
            <Field
              key={f.name}
              name={`sec:${f.name}`}
              id={`${key}sec-${f.name}`}
              label={label(f.name)}
              required={f.required && !space?.secrets_set.includes(f.name)}
              type="password"
              autoComplete="off"
              placeholder={space?.secrets_set.includes(f.name) ? "•••••• (inchangé)" : undefined}
            />
          ) : (
            <Field
              key={f.name}
              name={`opt:${f.name}`}
              id={`${key}opt-${f.name}`}
              label={label(f.name)}
              type={f.kind === "number" ? "number" : "text"}
              required={f.required}
              placeholder={FIELD_HINTS[provider]?.[f.name]}
              defaultValue={space?.options[f.name] ?? f.default}
            />
          ),
        )}
        {others.length > 0 && (
          <fieldset className="rounded border border-line p-3 sm:col-span-2">
            <legend className="px-1 text-sm font-medium">Copies de sécurité</legend>
            <p className="mb-2 text-xs text-muted">
              Chaque fichier écrit ici est aussi copié sur les espaces cochés (autre NAS, cloud…). Si cet espace
              tombe, les fichiers sont lus depuis une copie.
            </p>
            <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1">
              {others.map((o) => (
                <label key={o.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    name="mirror"
                    value={o.id}
                    defaultChecked={space?.mirror_ids.includes(o.id)}
                    className="size-4"
                  />
                  {o.name} <span className="text-muted">({o.provider_label})</span>
                </label>
              ))}
            </div>
            <Select
              name="mirror_mode"
              id={`${key}mirror-mode`}
              label="Moment de la copie"
              defaultValue={space?.mirror_mode ?? "async"}
              options={[
                { value: "async", label: "En arrière-plan (rapide, recommandé)" },
                { value: "sync", label: "Avant de confirmer l'enregistrement (plus sûr, plus lent)" },
              ]}
            />
          </fieldset>
        )}
        <input type="hidden" name="mirrors_shown" value={others.length > 0 ? "1" : ""} />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="is_default" defaultChecked={space?.is_default} className="size-4" />
          Espace par défaut (pour les applications sans affectation)
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="is_active" defaultChecked={space?.is_active ?? true} className="size-4" />
          Actif
        </label>
        <div className="flex justify-end sm:col-span-2">
          <button className="btn-primary px-6" disabled={pending}>
            <Save className="size-4" aria-hidden /> Enregistrer et tester
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}

export function SpaceButtons({ id, mirrored }: { id: number; mirrored?: boolean }) {
  const [checkState, check, checking] = useActionState<FormState, FormData>(checkSpace, {});
  const [fillState, fill, filling] = useActionState<FormState, FormData>(backfillSpace, {});
  const [syncState, sync, syncing] = useActionState<FormState, FormData>(syncSpace, {});
  const [delState, del, deleting] = useActionState<FormState, FormData>(deleteSpace, {});
  return (
    <span className="flex items-center gap-1">
      <ActionForm action={check} state={checkState}>
        <input type="hidden" name="id" value={id} />
        <button className="btn-secondary px-2" disabled={checking} title="Tester la connexion">
          <RefreshCw className="size-4" aria-hidden />
          <span className="sr-only">Tester</span>
        </button>
      </ActionForm>
      {mirrored && (
        <>
          <ActionForm action={fill} state={fillState}>
            <input type="hidden" name="id" value={id} />
            <button
              className="btn-secondary px-2"
              disabled={filling}
              title="Rattraper l'existant : copier aussi les fichiers déjà enregistrés"
            >
              <CopyPlus className="size-4" aria-hidden />
              <span className="sr-only">Rattraper l&apos;existant</span>
            </button>
          </ActionForm>
          <ActionForm action={sync} state={syncState}>
            <input type="hidden" name="id" value={id} />
            <button
              className="btn-secondary px-2 text-xs"
              disabled={syncing}
              title="Relancer les copies en échec et vérifier un échantillon"
            >
              {syncing ? "…" : "Synchroniser"}
            </button>
          </ActionForm>
        </>
      )}
      <ActionForm action={del} state={delState}>
        <input type="hidden" name="id" value={id} />
        <button className="btn-secondary px-2 text-danger-text" disabled={deleting} title="Supprimer">
          <Trash2 className="size-4" aria-hidden />
          <span className="sr-only">Supprimer</span>
        </button>
      </ActionForm>
      {delState.error && <FormAlert state={delState} />}
    </span>
  );
}

export function AssignForm({
  entityId,
  apps,
  spaces,
}: {
  entityId: number;
  apps: { value: string; label: string }[];
  spaces: SpaceRow[];
}) {
  const [state, action, pending] = useActionState<FormState, FormData>(assign, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2">
      <input type="hidden" name="entity_id" value={entityId} />
      <Select name="app" label="Application" required picker options={apps} placeholder="—" />
      <Field name="purpose" label="Besoin (facultatif)" placeholder="ex. attachments" className="w-48" />
      <Select
        name="space_id"
        label="Espace"
        required
        placeholder="—"
        options={spaces.filter((s) => s.is_active).map((s) => ({ value: s.id, label: s.name }))}
      />
      <button className="btn-primary" disabled={pending}>
        Affecter
      </button>
      <FormAlert state={state.ok ? {} : state} />
    </ActionForm>
  );
}

export function UnassignButton({ id }: { id: number }) {
  const [state, action, pending] = useActionState<FormState, FormData>(unassign, {});
  return (
    <ActionForm action={action} state={state}>
      <input type="hidden" name="id" value={id} />
      <button className="btn-secondary px-2" disabled={pending} title="Retirer l'affectation">
        <Trash2 className="size-4" aria-hidden />
        <span className="sr-only">Retirer</span>
      </button>
    </ActionForm>
  );
}
