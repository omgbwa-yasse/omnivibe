import type { Metadata } from "next";
import { cookies } from "next/headers";
import { THEME_COOKIE, THEMES, themeOf } from "@/lib/theme";

import { Hotkeys } from "@/components/hotkeys";
import { TopBar } from "@/components/top-bar";
import { I18nProvider } from "@/i18n/client";
import { getT } from "@/i18n/server";
import { TOKEN_COOKIE } from "@/lib/api";

import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: { default: "Omni", template: "%s · Omni" }, description: t("app.description") };
}

// Applies the OS color scheme before first paint, so there is no light flash in dark mode.
const themeScript = `if (matchMedia('(prefers-color-scheme: dark)').matches) document.documentElement.classList.add('dark')`;

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const { t, locale, dir } = await getT();
  const jar = await cookies();
  const signedIn = jar.has(TOKEN_COOKIE);
  const theme = THEMES[themeOf(jar.get(THEME_COOKIE)?.value)];
  return (
    <html
      lang={locale}
      dir={dir}
      suppressHydrationWarning
      style={
        {
          "--nav-bg": theme.bg,
          "--omni-brand": theme.bg,
          "--omni-brand-hover": theme.hover,
          "--omni-brand-subtle": theme.subtle,
        } as React.CSSProperties
      }
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-dvh">
        <I18nProvider locale={locale}>
          <a
            href="#main"
            className="sr-only focus:not-sr-only focus:fixed focus:start-2 focus:top-2 focus:z-[2000] btn-primary"
          >
            {t("app.skip")}
          </a>
          {signedIn && <TopBar />}
          {signedIn && <Hotkeys />}
          {/* Bottom padding on phones keeps content clear of the tab bar. */}
          <main id="main" className={signedIn ? "pb-16 md:pb-0" : ""}>
            {children}
          </main>
        </I18nProvider>
      </body>
    </html>
  );
}
