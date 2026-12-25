"use client";

import { useActionState } from "react";

import { signInStep, type Step } from "./actions";

/** Two steps: address or number, then the 6-digit code received. */
export function SignIn({ entity }: { entity: number }) {
  const [state, action, pending] = useActionState<Step, FormData>(signInStep, { step: "ident" });
  return (
    <form action={action} className="flex flex-col gap-3">
      <input type="hidden" name="entity" value={entity} />
      {state.error && (
        <p role="alert" className="rounded bg-red-50 p-2 text-sm text-red-800">
          {state.error}
        </p>
      )}
      {state.step === "ident" ? (
        <>
          <label htmlFor="ident" className="text-sm font-medium">
            Votre adresse électronique ou votre numéro de téléphone
          </label>
          <input
            id="ident"
            name="ident"
            required
            autoComplete="email"
            className="input"
            defaultValue={state.ident ?? ""}
            placeholder="nom@exemple.com ou 6 99 00 00 00"
          />
          <button type="submit" className="btn-primary" disabled={pending}>
            Recevoir un code
          </button>
        </>
      ) : (
        <>
          <p role="status" className="rounded bg-sky-50 p-2 text-sm text-sky-900">
            {state.info ?? "Un code vient de vous être envoyé."}
          </p>
          <input key="ident-hidden" type="hidden" name="ident" value={state.ident ?? ""} />
          <label htmlFor="code" className="text-sm font-medium">
            Code reçu (6 chiffres)
          </label>
          <input
            id="code"
            name="code"
            required
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9 ]{6,7}"
            maxLength={7}
            className="input text-center text-2xl tracking-[0.4em]"
            autoFocus
          />
          <button type="submit" className="btn-primary" disabled={pending}>
            Se connecter
          </button>
          <button
            type="submit"
            name="again"
            value="1"
            formNoValidate
            className="text-sm text-brand hover:underline"
            disabled={pending}
          >
            Renvoyer un code
          </button>
        </>
      )}
    </form>
  );
}
