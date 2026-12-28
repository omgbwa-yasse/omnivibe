import type { Metadata, Viewport } from "next";
import { cookies } from "next/headers";
import { THEME_COOKIE, THEMES, themeOf } from "@/lib/theme";

import { Hotkeys } from "@/components/hotkeys";
import { TopBar } from "@/components/top-bar";
import { I18nProvider } from "@/i18n/client";
import { getT } from "@/i18n/server";
import { request, TOKEN_COOKIE } from "@/lib/api";
import { DEFAULT_ICON_STYLE, IconStyleProvider, iconStyleOf, type IconStyle } from "@/lib/icon-style";
import { NAV_COOKIE, navModeOf } from "@/lib/nav-mode";
import { SideNav } from "@/components/side-nav";
import { PwaRegister } from "@/components/pwa-register";
import { ResponsiveTables } from "@/components/responsive-tables";

import "./globals.css";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return {
    title: { default: "Omni", template: "%s · Omni" },
    description: t("app.description"),
    applicationName: "Omni",
    appleWebApp: { capable: true, title: "Omni", statusBarStyle: "default" },
    icons: { icon: "/pwa/icon-192.png", apple: "/pwa/apple-touch-icon.png" },
  };
}

// viewport-fit=cover: the bottom bar reaches the screen edge and keeps clear of the home indicator.
export const viewport: Viewport = {
  themeColor: "#71639e",
  viewportFit: "cover",
  width: "device-width",
  initialScale: 1,
};

// Applies the OS color scheme before first paint, so there is no light flash in dark mode.
const themeScript = `if (matchMedia('(prefers-color-scheme: dark)').matches) document.documentElement.classList.add('dark')`;

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const { t, locale, dir } = await getT();
  const jar = await cookies();
  const signedIn = jar.has(TOKEN_COOKIE);
  let iconStyle: IconStyle = DEFAULT_ICON_STYLE;
  if (signedIn) {
    try {
      iconStyle = iconStyleOf((await request<{ style: string }>("GET", "/config/icon-style")).style);
    } catch {
      /* API unreachable: keep the default icons */
    }
  }
  const theme = THEMES[themeOf(jar.get(THEME_COOKIE)?.value)];
  return (
    <html
      lang={locale}
      dir={dir}
      data-nav={navModeOf(jar.get(NAV_COOKIE)?.value)}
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
          <IconStyleProvider style={iconStyle}>
            <a
              href="#main"
              className="sr-only focus:not-sr-only focus:fixed focus:start-2 focus:top-2 focus:z-[2000] btn-primary"
            >
              {t("app.skip")}
            </a>
            {signedIn && <TopBar />}
            {signedIn && <Hotkeys />}
            <PwaRegister />
            {signedIn && <ResponsiveTables />}
            {/* Bottom padding on phones keeps content clear of the tab bar. */}
            <div className="flex">
              {signedIn && <SideNav />}
              <main
                id="main"
                className={`min-w-0 flex-1 ${signedIn ? "pb-[calc(4.5rem+env(safe-area-inset-bottom))] md:pb-0" : ""}`}
              >
                {children}
              </main>
            </div>
          </IconStyleProvider>
        </I18nProvider>
      </body>
    </html>
  );
}
