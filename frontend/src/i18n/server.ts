import "server-only";

import { cookies } from "next/headers";
import { cache } from "react";

import { DEFAULT_LOCALE, LOCALE_COOKIE, getFixedT, intlLocale, isLocale, type Locale } from ".";

export type Localization = {
  language: string;
  region: string;
  direction: "ltr" | "rtl";
  intl: string;
  calendar: string;
  first_day: number;
  timezone: string;
  measurement: string;
  currency: string;
};

/** Module 4 — formats of the current entity for the current user (one API call per request). */
export const getLocalization = cache(async (): Promise<Localization | null> => {
  try {
    const [{ request }, { currentEntity }] = await Promise.all([import("@/lib/api"), import("@/lib/entity")]);
    const entity = await currentEntity();
    if (!entity) return null;
    return await request<Localization>("GET", `/localization/context?entity=${entity.id}`);
  } catch {
    return null; // signed out, module 4 not loaded…: interface language only
  }
});

export async function getLocale(): Promise<Locale> {
  const v = (await cookies()).get(LOCALE_COOKIE)?.value;
  if (isLocale(v)) return v;
  const loc = await getLocalization();
  return loc && isLocale(loc.language) ? loc.language : DEFAULT_LOCALE;
}

/**
 * `const { t, locale, intl, timeZone } = await getT()` in Server Components and Server Actions.
 * `intl` is the BCP 47 tag of module 4 (country formats, calendar, digits, hour cycle) in the
 * interface language; `timeZone` the entity's zone, for timestamps.
 */
export async function getT() {
  const locale = await getLocale();
  const loc = await getLocalization();
  const intl = loc ? loc.intl.replace(/^[a-z]{2,3}/, locale) : intlLocale(locale);
  return {
    t: getFixedT(locale),
    locale,
    intl,
    timeZone: loc?.timezone,
    dir: (loc && loc.language === locale ? loc.direction : "ltr") as "ltr" | "rtl",
  };
}
