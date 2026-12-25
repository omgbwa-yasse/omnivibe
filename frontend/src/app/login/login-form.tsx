"use client";

import { useActionState } from "react";
import { KeyRound, LogIn } from "lucide-react";

import { login, loginTwoFactor, type LoginState } from "@/app/auth-actions";
import { ActionForm, Field, FormAlert } from "@/components/form";
import { useT } from "@/i18n/client";

export function LoginForm({ next }: { next?: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<LoginState, FormData>(login, {});
  if (state.challenge) return <CodeStep next={next} challenge={state.challenge} />;
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-4">
      <FormAlert state={state} />
      {next && <input type="hidden" name="next" value={next} />}
      <Field name="username" label={t("auth.username")} required autoComplete="username" autoFocus />
      <Field name="password" label={t("auth.password")} type="password" required autoComplete="current-password" />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <LogIn className="size-4" aria-hidden /> {pending ? t("auth.submitting") : t("auth.submit")}
      </button>
    </ActionForm>
  );
}

/** Module 2 — second step: 6-digit code of the authenticator app, or a recovery code. */
function CodeStep({ next, challenge }: { next?: string; challenge: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<LoginState, FormData>(loginTwoFactor, { challenge });
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-4">
      <p className="text-sm text-muted">{t("auth.twoFactorHelp")}</p>
      <FormAlert state={state} />
      {next && <input type="hidden" name="next" value={next} />}
      <input type="hidden" name="challenge" value={state.challenge ?? challenge} />
      <Field
        name="code"
        label={t("auth.code")}
        required
        autoFocus
        autoComplete="one-time-code"
        inputMode="text"
        hint={t("auth.codeHint")}
      />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <KeyRound className="size-4" aria-hidden /> {t("auth.verify")}
      </button>
    </ActionForm>
  );
}
