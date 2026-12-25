import i18next, { type TFunction } from "i18next";

import en from "./en.json";
import fr from "./fr.json";

/** Interface languages. French is the default (omni-module-builder), English the fallback. */
export const LOCALES = ["fr", "en"] as const;
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = "fr";
export const LOCALE_COOKIE = "omni_locale";

export const isLocale = (v: unknown): v is Locale => LOCALES.includes(v as Locale);

const cache = new Map<Locale, TFunction>();

/** A `t` function bound to one locale. Synchronous: resources are bundled, no loading step. */
export function getFixedT(locale: Locale): TFunction {
  let t = cache.get(locale);
  if (!t) {
    const instance = i18next.createInstance();
    void instance.init({
      lng: locale,
      fallbackLng: "en",
      resources: { fr: { translation: fr }, en: { translation: en } },
      initAsync: false,
      interpolation: { escapeValue: false }, // React escapes already
      returnNull: false,
    });
    t = instance.t.bind(instance) as TFunction;
    cache.set(locale, t);
  }
  return t;
}

/** BCP 47 tag for Intl formatters: an interface language, or the full tag of module 4 (passed through). */
export const intlLocale = (locale: string) => (locale === "fr" ? "fr-FR" : locale === "en" ? "en-GB" : locale);
