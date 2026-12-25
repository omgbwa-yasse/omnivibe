"use client";

import { useActionState, useState, useTransition } from "react";
import { KeyRound, RefreshCw, ShieldCheck, ShieldOff } from "lucide-react";

import { ActionForm, Field, FormAlert } from "@/components/form";
import { useT } from "@/i18n/client";

import { confirmSetup, disableTwoFactor, newRecoveryCodes, startSetup, type SecurityState } from "./actions";

function Codes({ codes }: { codes: string[] }) {
  const { t } = useT();
  return (
    <div className="rounded-md border border-line bg-warning-subtle p-3" role="status">
      <p className="mb-2 text-sm font-medium">{t("security.codesOnce")}</p>
      <ul className="grid grid-cols-2 gap-1 font-mono text-sm">
        {codes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ul>
    </div>
  );
}

export function TwoFactorPanel({ enabled, recoveryLeft }: { enabled: boolean; recoveryLeft: number }) {
  const { t } = useT();
  const [setup, setSetup] = useState<SecurityState | null>(null);
  const [starting, start] = useTransition();
  const [confirmState, confirmAction, confirming] = useActionState<SecurityState, FormData>(confirmSetup, {});
  const [recState, recAction, regenerating] = useActionState<SecurityState, FormData>(newRecoveryCodes, {});
  const [offState, offAction, disabling] = useActionState<SecurityState, FormData>(disableTwoFactor, {});

  if (confirmState.codes) {
    return (
      <section className="card flex flex-col gap-3 p-4">
        <FormAlert state={{ ok: confirmState.ok }} />
        <Codes codes={confirmState.codes} />
      </section>
    );
  }

  if (!enabled) {
    return (
      <section className="card flex flex-col gap-3 p-4" aria-labelledby="tf-title">
        <h2 id="tf-title" className="flex items-center gap-2 text-lg font-semibold">
          <ShieldOff className="size-5 text-muted" aria-hidden /> {t("security.off")}
        </h2>
        <p className="text-sm text-muted">{t("security.why")}</p>
        {offState.ok && <FormAlert state={offState} />}
        {setup?.error && <FormAlert state={setup} />}
        {!setup?.secret ? (
          <div>
            <button
              type="button"
              className="btn-primary"
              disabled={starting}
              onClick={() => start(async () => setSetup(await startSetup()))}
            >
              <ShieldCheck className="size-4" aria-hidden /> {t("security.enable")}
            </button>
          </div>
        ) : (
          <>
            <ol className="list-decimal space-y-2 ps-5 text-sm">
              <li>{t("security.step1")}</li>
              <li>
                {t("security.step2")}
                <span className="mt-1 block font-mono text-base tracking-wider break-all select-all">
                  {setup.secret.match(/.{1,4}/g)?.join(" ")}
                </span>
                <a href={setup.uri} className="text-brand hover:underline">
                  {t("security.openApp")}
                </a>
              </li>
              <li>{t("security.step3")}</li>
            </ol>
            <ActionForm action={confirmAction} state={confirmState} className="flex flex-wrap items-end gap-2">
              <FormAlert state={confirmState} />
              <Field name="code" label={t("auth.code")} required autoComplete="one-time-code" inputMode="numeric" />
              <button type="submit" className="btn-primary" disabled={confirming}>
                <KeyRound className="size-4" aria-hidden /> {t("security.confirm")}
              </button>
            </ActionForm>
          </>
        )}
      </section>
    );
  }

  return (
    <div className="grid gap-4">
      <section className="card flex flex-col gap-2 p-4" aria-labelledby="tf-on">
        <h2 id="tf-on" className="flex items-center gap-2 text-lg font-semibold">
          <ShieldCheck className="size-5 text-success-text" aria-hidden /> {t("security.on")}
        </h2>
        <p className="text-sm">{t("security.left", { count: recoveryLeft })}</p>
      </section>
      <section className="card flex flex-col gap-3 p-4" aria-labelledby="tf-rec">
        <h2 id="tf-rec" className="font-semibold">
          {t("security.newCodes")}
        </h2>
        {recState.codes ? (
          <Codes codes={recState.codes} />
        ) : (
          <ActionForm action={recAction} state={recState} className="flex flex-wrap items-end gap-2">
            <FormAlert state={recState} />
            <Field name="code" id="rec-code" label={t("auth.code")} required autoComplete="one-time-code" />
            <button type="submit" className="btn-secondary" disabled={regenerating}>
              <RefreshCw className="size-4" aria-hidden /> {t("security.regenerate")}
            </button>
          </ActionForm>
        )}
      </section>
      <section className="card flex flex-col gap-3 p-4" aria-labelledby="tf-off">
        <h2 id="tf-off" className="font-semibold">
          {t("security.disable")}
        </h2>
        <ActionForm action={offAction} state={offState} className="flex flex-wrap items-end gap-2">
          <FormAlert state={offState} />
          <Field name="password" label={t("auth.password")} type="password" required autoComplete="current-password" />
          <Field name="code" id="off-code" label={t("auth.code")} required autoComplete="one-time-code" />
          <button type="submit" className="btn-secondary text-danger-text" disabled={disabling}>
            <ShieldOff className="size-4" aria-hidden /> {t("security.disable")}
          </button>
        </ActionForm>
      </section>
    </div>
  );
}
