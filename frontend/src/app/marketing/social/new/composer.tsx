"use client";

import Link from "next/link";
import { useActionState, useState } from "react";

import { ActionForm, Field, FormAlert, type FormState, TextArea, fieldError } from "@/components/form";

import { compose } from "../actions";
import { NETWORK } from "../tabs";

export type Target = { value: string; network: string; account: string; demo: boolean };

/** One text for every chosen network, sent now or at a date. */
export function Composer({ targets, approval, en }: { targets: Target[]; approval: boolean; en: boolean }) {
  const [state, run, pending] = useActionState<FormState, FormData>(compose, {});
  const [chosen, setChosen] = useState<string[]>(
    targets.filter((t) => t.network === "facebook" || targets.length === 1).map((t) => t.value),
  );
  const [later, setLater] = useState(false);
  const instagram = targets.some((t) => t.network === "instagram" && chosen.includes(t.value));
  const err = (name: string) => fieldError(state, name);
  const action = approval
    ? en
      ? "Send for approval"
      : "Envoyer en validation"
    : later
      ? en
        ? "Schedule"
        : "Programmer"
      : en
        ? "Publish"
        : "Publier";
  return (
    <ActionForm action={run} state={state} className="card flex flex-col gap-4 p-4" aria-busy={pending}>
      <FormAlert state={state} />
      <fieldset>
        <legend className="mb-1 text-sm font-medium">{en ? "Publish on" : "Publier sur"}</legend>
        <div className="flex flex-col">
          {targets.map((t) => (
            <label key={t.value} className="flex min-h-10 items-center gap-2">
              <input
                type="checkbox"
                name="targets"
                value={t.value}
                checked={chosen.includes(t.value)}
                onChange={(e) =>
                  setChosen((c) => (e.target.checked ? [...c, t.value] : c.filter((v) => v !== t.value)))
                }
              />
              {NETWORK[t.network] ?? t.network}
              <span className="text-sm text-muted">
                {t.account}
                {t.demo && (en ? " · demonstration, nothing is sent" : " · démonstration, rien n’est envoyé")}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <TextArea name="body" label={en ? "Text" : "Texte"} rows={7} maxLength={2200} error={err("body")} />
      <Field name="hashtags" label="Hashtags" placeholder="#Douala #Promo" maxLength={255} error={err("hashtags")} />
      <Field
        name="asset_url"
        type="url"
        label={en ? "Image link" : "Lien de l’image"}
        required={instagram}
        placeholder="https://"
        hint={
          en
            ? "Public address of a JPEG image. Required for Instagram."
            : "Adresse publique d’une image JPEG. Obligatoire pour Instagram."
        }
        error={err("asset_url")}
      />
      <Field
        name="title"
        label={en ? "Internal title" : "Titre interne"}
        maxLength={200}
        hint={en ? "Shown in the calendar only." : "Visible seulement dans le calendrier."}
        error={err("title")}
      />
      <fieldset>
        <legend className="mb-1 text-sm font-medium">{en ? "When" : "Quand"}</legend>
        <div className="flex flex-wrap gap-x-6">
          <label className="flex min-h-10 items-center gap-2">
            <input type="radio" name="when" value="now" checked={!later} onChange={() => setLater(false)} />
            {approval ? (en ? "As soon as approved" : "Dès la validation") : en ? "Now" : "Maintenant"}
          </label>
          <label className="flex min-h-10 items-center gap-2">
            <input type="radio" name="when" value="later" checked={later} onChange={() => setLater(true)} />
            {en ? "At a date" : "À une date"}
          </label>
        </div>
        {later && (
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            <Field name="publish_on" type="date" label="Date" required error={err("publish_on")} />
            <Field name="publish_time" type="time" label={en ? "Time" : "Heure"} required defaultValue="09:00" />
          </div>
        )}
      </fieldset>
      <div className="flex gap-2">
        <button type="submit" className="btn-primary" disabled={pending || !chosen.length}>
          {action}
        </button>
        <Link href="/marketing/social" className="btn-secondary">
          {en ? "Back to the posts" : "Retour aux publications"}
        </Link>
      </div>
    </ActionForm>
  );
}
