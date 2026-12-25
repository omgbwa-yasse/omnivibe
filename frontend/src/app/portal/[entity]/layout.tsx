import Link from "next/link";
import { notFound } from "next/navigation";
import { Archive, UserRound } from "lucide-react";

import { getT } from "@/i18n/server";
import { portalFetch, type Home } from "@/lib/portal";

/** Public portal of the historical archives: its own header, no ERP navigation. */
export default async function PortalLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ entity: string }>;
}) {
  const { entity } = await params;
  const { t } = await getT();
  const home = await portalFetch<Home>(entity, "/home").catch(() => null);
  if (!home) notFound();
  const base = `/portal/${entity}`;
  return (
    <div className="min-h-dvh bg-surface">
      <header className="border-b border-border bg-[var(--nav-bg)] text-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-4 px-4 py-3">
          <Link href={base} className="flex items-center gap-2 text-lg font-medium">
            <Archive className="size-5" aria-hidden /> {home.title}
          </Link>
          <nav aria-label={t("portal.nav")} className="ms-auto flex flex-wrap items-center gap-4 text-sm">
            <Link href={`${base}?q=`}>{t("portal.search")}</Link>
            {home.pages.map((p) => (
              <Link key={p.slug} href={`${base}/pages/${p.slug}`}>
                {p.title}
              </Link>
            ))}
            <Link href={`${base}/space`} className="flex items-center gap-1">
              <UserRound className="size-4" aria-hidden /> {t("portal.space")}
            </Link>
          </nav>
        </div>
      </header>
      <div className="mx-auto max-w-5xl px-4 py-6">{children}</div>
      <footer className="mx-auto max-w-5xl px-4 py-6 text-xs text-muted">
        {home.institution} · {home.hours}
      </footer>
    </div>
  );
}
