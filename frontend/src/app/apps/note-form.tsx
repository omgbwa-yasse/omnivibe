"use client";

import { useActionState } from "react";

import { ActionForm, FormAlert, type FormState } from "@/components/form";
import type { AppsText } from "@/lib/apps-text";

import { addNote } from "./actions";

export function NoteForm({ endpoint, id, page, text }: { endpoint: string; id: string; page: string; text: AppsText }) {
  const [state, run, pending] = useActionState<FormState, FormData>(addNote, {});
  return (
    <ActionForm action={run} state={state} className="flex flex-col gap-2">
      <input type="hidden" name="__endpoint" value={endpoint} />
      <input type="hidden" name="__id" value={id} />
      <input type="hidden" name="__page" value={page} />
      <label htmlFor="note-text" className="sr-only">
        {text.noteLabel}
      </label>
      <textarea
        id="note-text"
        name="text"
        rows={2}
        required
        maxLength={4000}
        placeholder={text.notePlaceholder}
        className="input h-auto py-1.5"
      />
      <div>
        <button className="btn-secondary" disabled={pending}>
          {text.noteAdd}
        </button>
      </div>
      <FormAlert state={state} />
    </ActionForm>
  );
}
