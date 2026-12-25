"use client";

import { useFormStatus } from "react-dom";

import { useT } from "@/i18n/client";

/** Words that mark an action as destructive or hard to undo (French and English labels). */
export const DESTRUCTIVE =
  /supprim|effac|retir|d[ée]li|annul|r[ée]voq|rejet|refus|archiv|delete|remove|unlink|cancel|revoke|reject|archive|purge|cl[ôo]tur|close/i;

/**
 * Submit button that asks for confirmation when its action is destructive (Fitts / Peak-End: an easy
 * mis-click must not destroy data) and shows that the request is running (Doherty: feedback at once).
 */
export function ConfirmButton({
  children,
  confirm,
  className = "btn-secondary",
  ...rest
}: {
  children: React.ReactNode;
  confirm?: string | false;
  className?: string;
} & Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "type" | "children">) {
  const { t } = useT();
  const { pending } = useFormStatus();
  const text = typeof children === "string" ? children : (rest["aria-label"] ?? "");
  const ask =
    confirm === false
      ? null
      : (confirm ?? (DESTRUCTIVE.test(text) ? t("common.confirmAction", { action: text }) : null));
  return (
    <button
      type="submit"
      {...rest}
      className={`${className} ${pending ? "cursor-wait opacity-60" : ""}`}
      aria-busy={pending || undefined}
      disabled={pending || rest.disabled}
      onClick={(e) => {
        if (ask && !window.confirm(ask)) e.preventDefault();
        rest.onClick?.(e);
      }}
    >
      {children}
    </button>
  );
}
