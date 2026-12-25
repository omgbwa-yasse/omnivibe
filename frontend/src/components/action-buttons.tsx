"use client";

import { useActionState } from "react";
import { MoreHorizontal } from "lucide-react";

import { DESTRUCTIVE } from "@/components/confirm-button";
import { ActionForm, Field, FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

/** One primary and two secondary actions stay visible; the rest go into "More actions" (Hick). */
const MAX_VISIBLE = 3;

export type ActionChoice = { value: string; label: string };

/**
 * One visible button per transition instead of a drop-down plus "Go" (Hick / Fitts: the choice is
 * seen and made in one click). The first action is the primary one; refusing or cancelling asks for
 * confirmation. Hidden fields travel with every button.
 */
export function ActionButtons({
  action,
  hidden,
  choices,
  reasonLabel,
  reasonId,
  name = "action",
  current,
  reasonName = "reason",
  reasonRequired,
}: {
  action: (prev: FormState, form: FormData) => Promise<FormState>;
  hidden: Record<string, string>;
  choices: ActionChoice[];
  reasonLabel?: string;
  reasonId?: string;
  /** Field the clicked button sends (default `action`). */
  name?: string;
  /** Value shown as the current step (pressed, not clickable). */
  current?: string;
  reasonName?: string;
  reasonRequired?: boolean;
}) {
  const { t } = useT();
  const [state, run, pending] = useActionState<FormState, FormData>(action, {});
  if (choices.length === 0) return null;
  const visible = choices.slice(0, MAX_VISIBLE);
  const overflow = choices.slice(MAX_VISIBLE);
  const renderButton = (c: ActionChoice, i: number, inMenu: boolean) => {
    const danger = DESTRUCTIVE.test(c.label) || /reject|cancel/.test(c.value);
    const primary = !inMenu && (c.value === current || (i === 0 && !danger && current === undefined));
    return (
      <button
        key={c.value}
        type="submit"
        name={name}
        value={c.value}
        disabled={pending || c.value === current}
        aria-pressed={current !== undefined ? c.value === current : undefined}
        aria-busy={pending || undefined}
        data-hotkey={primary && c.value !== current ? "v" : undefined}
        className={`${primary ? "btn-primary" : "btn-secondary"} ${inMenu ? "w-full justify-start border-0" : ""} ${danger ? "text-danger" : ""}`}
        onClick={(e) => {
          if (danger && !window.confirm(t("common.confirmAction", { action: c.label }))) e.preventDefault();
        }}
      >
        {c.label}
      </button>
    );
  };
  return (
    <ActionForm action={run} state={state} className="flex flex-col gap-2">
      <div className="flex flex-wrap items-end gap-2">
        {Object.entries(hidden).map(([k, v]) => (
          <input key={k} type="hidden" name={k} value={v} />
        ))}
        {reasonLabel && (
          <Field name={reasonName} id={reasonId} label={reasonLabel} required={reasonRequired} className="w-44" />
        )}
        {visible.map((c, i) => renderButton(c, i, false))}
        {overflow.length > 0 && (
          <details className="relative">
            <summary className="btn-secondary cursor-pointer list-none" aria-label={t("common.moreActions")}>
              <MoreHorizontal className="size-4" aria-hidden />
            </summary>
            <div className="absolute end-0 z-20 mt-1 flex min-w-44 flex-col gap-1 rounded-md border border-line bg-surface p-1 shadow-md">
              {overflow.map((c, i) => renderButton(c, i + MAX_VISIBLE, true))}
            </div>
          </details>
        )}
      </div>
      <FormAlert state={state} />
    </ActionForm>
  );
}
