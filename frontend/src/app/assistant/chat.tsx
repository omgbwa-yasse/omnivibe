"use client";

import { useActionState } from "react";
import { Check, Send, X } from "lucide-react";

import { ActionForm, FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { AiConversation } from "@/lib/api";

import { decideAction, sendMessage } from "./actions";

/** Thread of one conversation, the pending actions, and the message box. */
export function Chat({ conversation }: { conversation: AiConversation }) {
  const { t } = useT();
  const [state, send, sending] = useActionState<FormState, FormData>(sendMessage, {});
  const [decision, decide, deciding] = useActionState<FormState, FormData>(decideAction, {});
  const pending = conversation.pending ?? [];
  return (
    <div className="flex min-h-[60vh] flex-col gap-3">
      <ol className="flex flex-1 flex-col gap-3" aria-live="polite">
        {(conversation.messages ?? []).map((m) => (
          <li
            key={m.id}
            className={`max-w-[85%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap ${
              m.role === "user" ? "self-end bg-brand-subtle" : "self-start border border-line bg-surface"
            }`}
          >
            <span className="sr-only">{m.role === "user" ? t("ai.you") : t("ai.assistant")} : </span>
            {m.content}
          </li>
        ))}
        {sending && <li className="self-start text-sm text-muted">{t("ai.thinking")}</li>}
      </ol>
      {pending.map((p) => (
        <form key={p.id} action={decide} className="rounded-lg border border-line bg-warning-subtle p-3 text-sm">
          <input type="hidden" name="call" value={p.id} />
          <p className="mb-1 font-medium">{t("ai.confirmTitle", { tool: p.tool })}</p>
          <pre className="mb-2 overflow-x-auto text-xs">{JSON.stringify(p.arguments, null, 2)}</pre>
          {p.access === "sensitive" && (
            <label className="mb-2 flex flex-col">
              {t("ai.reason")}
              <input name="reason" required className="input" />
            </label>
          )}
          <div className="flex gap-2">
            <button type="submit" name="decision" value="confirm" className="btn-primary" disabled={deciding}>
              <Check className="size-4" aria-hidden /> {t("ai.confirm")}
            </button>
            <button type="submit" name="decision" value="refuse" className="btn-secondary" disabled={deciding}>
              <X className="size-4" aria-hidden /> {t("ai.refuse")}
            </button>
          </div>
          {decision.error && <FormAlert state={decision} />}
        </form>
      ))}
      <ActionForm action={send} state={state} className="flex flex-col gap-2">
        {state.error && <FormAlert state={state} />}
        <input type="hidden" name="conversation" value={conversation.id} />
        <label htmlFor="ai-text" className="sr-only">
          {t("ai.placeholder")}
        </label>
        <div className="flex gap-2">
          <textarea
            id="ai-text"
            name="text"
            rows={2}
            required
            placeholder={t("ai.placeholder")}
            className="input flex-1"
            disabled={pending.length > 0}
          />
          <button type="submit" className="btn-primary self-end" disabled={sending || pending.length > 0}>
            <Send className="size-4" aria-hidden /> {t("ai.send")}
          </button>
        </div>
        <p className="text-xs text-muted">{t("ai.disclaimer")}</p>
      </ActionForm>
    </div>
  );
}
