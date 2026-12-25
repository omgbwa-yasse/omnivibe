"use client";

import { createContext, useContext } from "react";

import { DEFAULT_LOCALE, getFixedT, type Locale } from ".";

const LocaleContext = createContext<Locale>(DEFAULT_LOCALE);

export function I18nProvider({ locale, children }: { locale: Locale; children: React.ReactNode }) {
  return <LocaleContext.Provider value={locale}>{children}</LocaleContext.Provider>;
}

/** `const { t, locale } = useT()` in Client Components. */
export function useT() {
  const locale = useContext(LocaleContext);
  return { t: getFixedT(locale), locale };
}
