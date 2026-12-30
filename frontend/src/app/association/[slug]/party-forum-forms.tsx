"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, TextArea, fieldError, type FormState } from "@/components/form";

import { createTopic, reply } from "./party-forum-actions";

export function TopicForm({ entity, party, base, en }: { entity: number; party: number; base: string; en: boolean }) {
  const [state, action, pending] = useActionState<FormState, FormData>(createTopic, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <input type="hidden" name="entity" value={entity} />
      <input type="hidden" name="party" value={party} />
      <input type="hidden" name="base" value={base} />
      <Field name="title" label={en ? "Title" : "Titre"} required error={fieldError(state, "title")} />
      <TextArea name="body" label="Message" error={fieldError(state, "body")} />
      <button type="submit" className="btn-primary self-end px-6" disabled={pending}>
        {en ? "Create the topic" : "Créer le sujet"}
      </button>
    </ActionForm>
  );
}

export function ReplyForm({ topic, base, en }: { topic: number; base: string; en: boolean }) {
  const [state, action, pending] = useActionState<FormState, FormData>(reply, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <input type="hidden" name="topic" value={topic} />
      <input type="hidden" name="base" value={base} />
      <TextArea name="body" label={en ? "Your reply" : "Votre réponse"} required error={fieldError(state, "body")} />
      <button type="submit" className="btn-primary self-end px-6" disabled={pending}>
        {en ? "Send" : "Envoyer"}
      </button>
    </ActionForm>
  );
}
