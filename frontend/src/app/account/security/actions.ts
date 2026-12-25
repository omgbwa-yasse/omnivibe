"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export type SecurityState = FormState & { secret?: string; uri?: string; codes?: string[] };

/** A01 — new secret to enter in the authenticator app. */
export async function startSetup(): Promise<SecurityState> {
  try {
    return await request<{ secret: string; uri: string }>("POST", "/auth/2fa/setup");
  } catch (err) {
    return toFormState(err);
  }
}

/** A02 — first code: 2FA on, recovery codes shown once. */
export async function confirmSetup(prev: SecurityState, form: FormData): Promise<SecurityState> {
  try {
    const r = await request<{ recovery_codes: string[] }>("POST", "/auth/2fa/confirm", {
      code: String(form.get("code") ?? ""),
    });
    refresh();
    return { codes: r.recovery_codes, ok: (await getT()).t("security.enabled") };
  } catch (err) {
    return { ...prev, ...(await toFormState(err)) };
  }
}

/** A05 — new recovery codes. */
export async function newRecoveryCodes(_prev: SecurityState, form: FormData): Promise<SecurityState> {
  try {
    const r = await request<{ recovery_codes: string[] }>("POST", "/auth/2fa/recovery", {
      code: String(form.get("code") ?? ""),
    });
    refresh();
    return { codes: r.recovery_codes };
  } catch (err) {
    return toFormState(err);
  }
}

/** A04 — password and code required. */
export async function disableTwoFactor(_prev: SecurityState, form: FormData): Promise<SecurityState> {
  try {
    await request("POST", "/auth/2fa/disable", {
      password: String(form.get("password") ?? ""),
      code: String(form.get("code") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("security.disabled") };
}

/** Organisation policy (installation administrators). */
export async function savePolicy(_prev: SecurityState, form: FormData): Promise<SecurityState> {
  try {
    await request("PUT", "/auth/security-policy", {
      organisation: Number(form.get("organisation")),
      two_factor_policy: String(form.get("two_factor_policy") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("security.policySaved") };
}
