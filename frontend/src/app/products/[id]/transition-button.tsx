"use client";

import { useActionState } from "react";
import { Archive, ArchiveRestore } from "lucide-react";

import { FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { productTransition } from "../actions";

export function TransitionButton({ id, action }: { id: string; action: "archive" | "restore" }) {
  const { t } = useT();
  const [state, run, pending] = useActionState<FormState, FormData>(productTransition, {});
  const Icon = action === "archive" ? Archive : ArchiveRestore;
  return (
    <form action={run} className="flex items-center gap-2">
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="action" value={action} />
      <button type="submit" className="btn-secondary" disabled={pending}>
        <Icon className="size-4" aria-hidden /> {t(`products.do.${action}`)}
      </button>
      {state.error && <FormAlert state={state} />}
    </form>
  );
}
