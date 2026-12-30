"use client";

import { useActionState, useState } from "react";

import { ActionForm, Field, type FormState, Select } from "@/components/form";

import { commentOp } from "../actions";
import { Problem } from "../op-form";

const useOp = () => useActionState<FormState, FormData>(commentOp, {});

/** Public answer under the comment; a ready answer fills the box and stays editable. */
export function ReplyForm({ id, canned, en }: { id: number; canned: { name: string; text: string }[]; en: boolean }) {
  const [text, setText] = useState("");
  const [state, run, pending] = useActionState<FormState, FormData>(async (prev, form) => {
    const next = await commentOp(prev, form);
    if (next.ok) setText("");
    return next;
  }, {});
  return (
    <ActionForm action={run} state={state} className="flex flex-col gap-2" aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="op" value="reply" />
      <label htmlFor="comment-reply" className="text-sm font-medium">
        {en ? "Public answer" : "Réponse publique"}
      </label>
      <textarea
        id="comment-reply"
        name="text"
        rows={3}
        required
        maxLength={2200}
        className="input h-auto py-2"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Problem state={state} />
      <div className="flex flex-wrap items-center gap-2">
        <button type="submit" className="btn-primary" disabled={pending}>
          {en ? "Answer" : "Répondre"}
        </button>
        {canned.length > 0 && (
          <select
            className="input w-auto"
            aria-label={en ? "Insert a ready answer" : "Insérer une réponse type"}
            value=""
            onChange={(e) => setText(canned[Number(e.target.value)].text)}
          >
            <option value="" disabled>
              {en ? "Ready answers" : "Réponses types"}
            </option>
            {canned.map((c, i) => (
              <option key={i} value={i}>
                {c.name}
              </option>
            ))}
          </select>
        )}
      </div>
    </ActionForm>
  );
}

export function HideButton({ id, hidden, en }: { id: number; hidden: boolean; en: boolean }) {
  const [state, run, pending] = useOp();
  return (
    <form action={run} aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="op" value={hidden ? "unhide" : "hide"} />
      <button type="submit" className="min-h-6 underline" disabled={pending}>
        {hidden ? (en ? "Show again" : "Réafficher") : en ? "Hide" : "Masquer"}
      </button>
      <Problem state={state} />
    </form>
  );
}

export function ThreadOps({
  id,
  state: thread,
  agents,
  assignee,
  en,
}: {
  id: number;
  state: "new" | "answered" | "closed";
  agents: { id: number; name: string }[];
  assignee: number | null;
  en: boolean;
}) {
  const [state, run, pending] = useOp();
  const reopen = thread !== "new";
  return (
    <div className="flex flex-wrap items-end gap-3">
      <form action={run} className="flex items-end gap-2" aria-busy={pending}>
        <input type="hidden" name="id" value={id} />
        <input type="hidden" name="op" value="assign" />
        <Select
          key={assignee ?? 0}
          name="user_id"
          id="comment-assignee"
          label={en ? "Assigned to" : "Confié à"}
          placeholder={en ? "Nobody" : "Personne"}
          defaultValue={assignee ?? ""}
          options={agents.map((a) => ({ value: a.id, label: a.name }))}
        />
        <button type="submit" className="btn-secondary" disabled={pending}>
          {en ? "Assign" : "Confier"}
        </button>
      </form>
      <form action={run} aria-busy={pending}>
        <input type="hidden" name="id" value={id} />
        <input type="hidden" name="op" value={reopen ? "reopen" : "close"} />
        <button type="submit" className="btn-secondary" disabled={pending}>
          {reopen
            ? en
              ? "Back to handle"
              : "Remettre à traiter"
            : en
              ? "Close without answering"
              : "Classer sans répondre"}
        </button>
      </form>
      <Problem state={state} />
    </div>
  );
}

/** The interested person becomes a lead of the CRM; the phone or e-mail found in the comment is proposed. */
export function LeadForm({ id, reach, en }: { id: number; reach: string; en: boolean }) {
  const [state, run, pending] = useOp();
  return (
    <ActionForm action={run} state={state} className="flex flex-col gap-2" aria-busy={pending}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="op" value="create_lead" />
      <div className="flex flex-wrap items-end gap-2">
        <Field
          name="contact"
          id="lead-contact"
          label={en ? "Phone or e-mail" : "Téléphone ou e-mail"}
          defaultValue={reach}
          required
        />
        <button type="submit" className="btn-secondary" disabled={pending}>
          {en ? "Create a CRM lead" : "Créer une piste CRM"}
        </button>
      </div>
      <Problem state={state} />
    </ActionForm>
  );
}
