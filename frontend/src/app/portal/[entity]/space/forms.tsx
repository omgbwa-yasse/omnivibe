"use client";

import { useActionState, useState } from "react";
import { LogIn, LogOut, Send, UserPlus, X } from "lucide-react";

import { ActionForm, Field, FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { cancelAction, loginAction, logoutAction, registerAction, requestAction } from "../actions";

export function LoginForm({ entity }: { entity: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(loginAction.bind(null, entity), {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <Field name="email" type="email" label={t("portal.email")} required autoComplete="email" />
      <Field name="password" type="password" label={t("portal.password")} required autoComplete="current-password" />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <LogIn className="size-4" aria-hidden /> {t("portal.signIn")}
      </button>
    </ActionForm>
  );
}

export function RegisterForm({ entity }: { entity: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(registerAction.bind(null, entity), {});
  const err = (k: string) => state.fields?.[k]?.join(" ");
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <Field name="full_name" label={t("portal.fullName")} required error={err("full_name")} autoComplete="name" />
      <Field name="email" type="email" label={t("portal.email")} required error={err("email")} autoComplete="email" />
      <Field
        name="password"
        type="password"
        label={t("portal.password")}
        required
        error={err("password")}
        hint={t("portal.passwordHint")}
        autoComplete="new-password"
      />
      <Field name="phone" label={t("portal.phone")} autoComplete="tel" />
      <label className="flex flex-col gap-1 text-sm">
        {t("portal.category")}
        <select name="category" className="input" defaultValue="researcher">
          {["researcher", "student", "genealogist", "administration", "public"].map((c) => (
            <option key={c} value={c}>
              {t(`portal.categories.${c}`)}
            </option>
          ))}
        </select>
      </label>
      <Field name="research_topic" label={t("portal.topic")} />
      <label className="flex items-start gap-2 text-sm">
        <input type="checkbox" name="rules_accepted" required /> {t("portal.rules")}
      </label>
      {err("rules_accepted") && <p className="text-sm text-danger">{err("rules_accepted")}</p>}
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <UserPlus className="size-4" aria-hidden /> {t("portal.register")}
      </button>
    </ActionForm>
  );
}

export function RequestForm({ entity, unitId }: { entity: string; unitId: number }) {
  const { t } = useT();
  const [kind, setKind] = useState("reading");
  const [state, action, pending] = useActionState<FormState, FormData>(requestAction.bind(null, entity), {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3">
      <FormAlert state={state} />
      <input type="hidden" name="unit_id" value={unitId} />
      <label className="flex flex-col gap-1 text-sm">
        {t("portal.kind")}
        <select name="kind" className="input" value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="reading">{t("portal.kinds.reading")}</option>
          <option value="reproduction">{t("portal.kinds.reproduction")}</option>
        </select>
      </label>
      {kind === "reading" ? (
        <Field name="wanted_on" type="date" label={t("portal.visitDate")} required />
      ) : (
        <>
          <label className="flex flex-col gap-1 text-sm">
            {t("portal.reproType")}
            <select name="reproduction_type" className="input" defaultValue="scan">
              {["scan", "photocopy", "certified", "file_copy"].map((c) => (
                <option key={c} value={c}>
                  {t(`portal.repro.${c}`)}
                </option>
              ))}
            </select>
          </label>
          <Field name="pages" type="number" min={1} defaultValue={1} label={t("portal.pages")} />
        </>
      )}
      <label className="flex flex-col gap-1 text-sm">
        {t("portal.reason")}
        <textarea name="reason" className="input" rows={2} />
      </label>
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        <Send className="size-4" aria-hidden /> {t("portal.send")}
      </button>
    </ActionForm>
  );
}

export function LogoutButton({ entity }: { entity: string }) {
  const { t } = useT();
  return (
    <form action={logoutAction.bind(null, entity)}>
      <button type="submit" className="btn">
        <LogOut className="size-4" aria-hidden /> {t("portal.signOut")}
      </button>
    </form>
  );
}

export function CancelButton({ entity, id }: { entity: string; id: number }) {
  const { t } = useT();
  return (
    <form action={cancelAction.bind(null, entity, id)}>
      <button type="submit" className="btn" aria-label={t("portal.cancel")}>
        <X className="size-4" aria-hidden /> {t("portal.cancel")}
      </button>
    </form>
  );
}
