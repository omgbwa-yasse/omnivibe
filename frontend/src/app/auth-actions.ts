"use server";

import { THEME_COOKIE, THEMES } from "@/lib/theme";
import { refresh } from "next/cache";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { LOCALE_COOKIE, isLocale } from "@/i18n";
import { getT } from "@/i18n/server";
import { API_URL, TOKEN_COOKIE, request } from "@/lib/api";
import { ENTITY_COOKIE } from "@/lib/entity";

const COOKIE = { httpOnly: true, sameSite: "lax", path: "/", secure: process.env.NODE_ENV === "production" } as const;

/** Only same-site relative paths are accepted as a return address (no open redirect). */
const safeNext = (v: FormDataEntryValue | null) => {
  const s = typeof v === "string" ? v : "";
  return s.startsWith("/") && !s.startsWith("//") && !s.startsWith("/login") ? s : "/";
};

export type LoginState = FormState & { challenge?: string };

async function openSession(token: string, next: FormDataEntryValue | null): Promise<never> {
  const jar = await cookies();
  jar.set(TOKEN_COOKIE, token, { ...COOKIE, maxAge: 60 * 60 * 12 });
  jar.delete(ENTITY_COOKIE);
  redirect(safeNext(next));
}

export async function login(_prev: LoginState, form: FormData): Promise<LoginState> {
  const { t } = await getT();
  let token: string;
  try {
    // Plain fetch: there is no token yet, and the adapter would send the previous one.
    const res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept-Language": (await getT()).locale },
      body: JSON.stringify({
        username: String(form.get("username") ?? ""),
        password: String(form.get("password") ?? ""),
      }),
      cache: "no-store",
    });
    const body = await res.json();
    if (!res.ok) return { error: body.message ?? t("errors.generic") };
    if (body.two_factor_required) return { challenge: body.challenge };
    token = body.token;
  } catch {
    return { error: t("errors.api") };
  }
  return openSession(token, form.get("next"));
}

/** Second step (module 2): the code of the authenticator app, or a recovery code. */
export async function loginTwoFactor(_prev: LoginState, form: FormData): Promise<LoginState> {
  const { t, locale } = await getT();
  const challenge = String(form.get("challenge") ?? "");
  let token: string;
  try {
    const res = await fetch(`${API_URL}/auth/login/2fa`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept-Language": locale },
      body: JSON.stringify({ challenge, code: String(form.get("code") ?? "") }),
      cache: "no-store",
    });
    const body = await res.json();
    if (!res.ok) return { challenge, error: body.message ?? t("errors.generic") };
    token = body.token;
  } catch {
    return { challenge, error: t("errors.api") };
  }
  return openSession(token, form.get("next"));
}

export async function logout() {
  try {
    await request("POST", "/auth/logout");
  } catch {
    // The token may already be revoked; the cookie is removed anyway.
  }
  const jar = await cookies();
  jar.delete(TOKEN_COOKIE);
  jar.delete(ENTITY_COOKIE);
  redirect("/login");
}

export async function setLocale(form: FormData) {
  const locale = form.get("locale");
  if (!isLocale(locale)) return;
  (await cookies()).set(LOCALE_COOKIE, locale, { ...COOKIE, httpOnly: false, maxAge: 60 * 60 * 24 * 365 });
  refresh();
}

/** Colour of the top bar and active buttons (lib/theme.ts). */
export async function setTheme(form: FormData) {
  const theme = String(form.get("theme") ?? "");
  if (!(theme in THEMES)) return;
  (await cookies()).set(THEME_COOKIE, theme, { ...COOKIE, httpOnly: false, maxAge: 60 * 60 * 24 * 365 });
  refresh();
}
