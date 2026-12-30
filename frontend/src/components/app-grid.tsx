"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { createElement, useState, useTransition } from "react";
import { ArrowDownAZ, Grid3x3, LayoutList, Pin, Rows3, Search, ShoppingBag, type LucideIcon } from "lucide-react";

import { saveHomeView } from "@/app/home-view-action";
import { useT } from "@/i18n/client";
import { APP_ICONS } from "@/lib/app-icons";
import { HOME_VIEWS, type HomeView } from "@/lib/home-view";
import { moduleIcon } from "@/lib/record-icons";

import { AppLogo } from "./app-logo";
import { LINKS } from "./nav-links";
import { MAX_PINS, togglePin, usePins } from "./pins";

export type HomeApp = { name: string; label: string; href: string | null; version?: string; description?: string };
type Entry = HomeApp & { category: string };

const VIEW_ICONS: Record<HomeView, LucideIcon> = {
  category: Rows3,
  mosaic: Grid3x3,
  list: LayoutList,
  alphabetical: ArrowDownAZ,
};

/** Lower case without accents, so « compta » finds « Comptabilité » and « ecole » finds « École ». */
const fold = (v: string) =>
  v
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

function Logo({ app, large }: { app: Entry; large?: boolean }) {
  if (APP_ICONS.has(app.name))
    return (
      <AppLogo
        name={app.name}
        className={large ? "size-14 shrink-0 drop-shadow-sm sm:size-16" : "size-12 drop-shadow-sm sm:size-14"}
      />
    );
  const icon = LINKS.find((l) => l.href === app.href)?.icon ?? moduleIcon(app.name);
  return (
    <span
      className={`grid shrink-0 place-items-center rounded-xl ${large ? "size-14 sm:size-16" : "size-12"} ${app.href ? "bg-brand-subtle text-brand" : "bg-gray-100 text-muted dark:bg-gray-800"}`}
    >
      {createElement(icon, { className: large ? "size-8" : "size-6", "aria-hidden": true })}
    </span>
  );
}

function PinButton({ app, className }: { app: Entry; className: string }) {
  const { t } = useT();
  const pins = usePins();
  const full = pins.length >= MAX_PINS;
  const href = app.href;
  if (!href) return null;
  const on = pins.includes(href);
  return (
    <button
      type="button"
      aria-pressed={on}
      disabled={!on && full}
      onClick={() => togglePin(href)}
      title={on ? t("nav.unpin") : full ? t("nav.pinFull", { max: MAX_PINS }) : t("nav.pin")}
      aria-label={`${on ? t("nav.unpin") : t("nav.pin")} — ${app.label}`}
      className={`z-10 hidden size-7 place-items-center rounded-md sm:grid ${className} ${
        on
          ? "bg-brand text-white"
          : "text-muted opacity-0 group-hover:opacity-100 hover:bg-gray-100 focus-visible:opacity-100 group-hover:disabled:opacity-40 dark:hover:bg-gray-800"
      }`}
    >
      <Pin className="size-4" aria-hidden />
    </button>
  );
}

function Tiles({ apps }: { apps: Entry[] }) {
  const { t } = useT();
  const tile =
    "card relative flex h-full w-full flex-col items-center gap-1.5 p-1 text-center max-sm:border-0 max-sm:bg-transparent max-sm:shadow-none sm:w-36 sm:gap-2 sm:p-3";
  return (
    <ul className="grid grid-cols-4 gap-x-1 gap-y-4 sm:flex sm:flex-wrap sm:justify-start sm:gap-3">
      {apps.map((a) =>
        a.href ? (
          <li key={a.name} className={`group ${tile}`}>
            <Link href={a.href} className="flex flex-col items-center gap-2 after:absolute after:inset-0">
              <Logo app={a} />
              <span className="text-xs leading-tight font-medium sm:text-sm">{a.label}</span>
            </Link>
            <PinButton app={a} className="absolute end-2 top-2" />
          </li>
        ) : (
          <li key={a.name} className={`${tile} opacity-50 grayscale`}>
            <Logo app={a} />
            <span className="text-xs leading-tight font-medium text-muted sm:text-sm">{a.label}</span>
            <span className="text-[11px] text-muted sm:text-xs">{t("home.soon")}</span>
          </li>
        ),
      )}
    </ul>
  );
}

/** One line per application, everything set from the left: logo, name over category, presentation, version. */
function Rows({ apps }: { apps: Entry[] }) {
  const { t } = useT();
  return (
    <ul className="card divide-y divide-line">
      {apps.map((a) => (
        <li
          key={a.name}
          className={`group relative flex items-center gap-4 px-3 py-3 sm:px-4 ${a.href ? "hover:bg-brand-subtle" : "opacity-50 grayscale"}`}
        >
          <Logo app={a} large />
          <div className="grid min-w-0 flex-1 gap-x-8 gap-y-1 lg:grid-cols-[19rem_minmax(0,44rem)_8rem] lg:items-center">
            <div className="min-w-0">
              {a.href ? (
                <Link href={a.href} className="text-lg leading-tight font-semibold after:absolute after:inset-0">
                  {a.label}
                </Link>
              ) : (
                <span className="text-lg leading-tight font-semibold">{a.label}</span>
              )}
              <p className="text-base text-muted">{a.href ? a.category : t("home.soon")}</p>
            </div>
            <p className="line-clamp-2 text-sm text-muted">{a.description}</p>
            <p className="text-sm text-muted">{a.version && t("home.version", { v: a.version })}</p>
          </div>
          <PinButton app={a} className="relative" />
        </li>
      ))}
    </ul>
  );
}

/** Home page: every application, by category, in one mosaic, as a list or from A to Z (choice kept in the account);
 *  working ones open and can be pinned to the top bar (MAX_PINS at most), the others are greyed out. */
export function AppGrid({
  title,
  groups,
  initialView,
}: {
  title: string;
  groups: { key: string; title: string; apps: HomeApp[] }[];
  initialView: HomeView;
}) {
  const { t } = useT();
  const pins = usePins();
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [view, setView] = useState(initialView);
  const [failed, setFailed] = useState(false);
  const [, start] = useTransition();

  const pick = (next: HomeView) => {
    if (next === view) return;
    setView(next); // shown at once, kept in the account in the background
    setFailed(false);
    start(async () => {
      const { ok } = await saveHomeView(next);
      if (!ok) setFailed(true);
    });
  };

  const words = fold(query).split(/\s+/).filter(Boolean);
  const shown = groups
    .map((g) => ({
      key: g.key,
      title: g.title,
      apps: g.apps
        .map((a): Entry => {
          const link = a.href ? LINKS.find((l) => l.href === a.href) : undefined;
          return { ...a, label: link ? t(link.label) : a.label, category: g.title };
        })
        .filter((a) => {
          const text = fold(`${a.label} ${g.title}`);
          return words.every((w) => text.includes(w));
        }),
    }))
    .filter((g) => g.apps.length);
  const sorted = shown.flatMap((g) => g.apps).sort((a, b) => fold(a.label).localeCompare(fold(b.label)));
  const letters = Object.entries(
    Object.groupBy(sorted, (a) => {
      const c = fold(a.label).charAt(0).toUpperCase();
      return /[A-Z]/.test(c) ? c : "#";
    }),
  ).map(([letter, apps]) => ({ key: letter, title: letter, apps: apps ?? [] }));
  const first = (view === "category" ? shown.flatMap((g) => g.apps) : sorted).find((a) => a.href);

  return (
    <>
      <div className="mb-2 flex flex-wrap items-center gap-x-6 gap-y-3">
        <h2 className="text-2xl font-medium">{title}</h2>
        <div role="search" className="relative w-full max-w-sm">
          <Search
            className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted"
            aria-hidden
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && first?.href) router.push(first.href);
              if (e.key === "Escape") setQuery("");
            }}
            placeholder={t("nav.searchApps", { defaultValue: "Rechercher une application…" })}
            aria-label={t("nav.searchApps", { defaultValue: "Rechercher une application…" })}
            autoComplete="off"
            className="input w-full ps-9"
          />
        </div>
        <div className="ms-auto flex flex-wrap items-center gap-3">
          <div role="group" aria-label={t("home.view.title")} className="card flex gap-0.5 p-0.5">
            {HOME_VIEWS.map((v) => {
              const Icon = VIEW_ICONS[v];
              return (
                <button
                  key={v}
                  type="button"
                  aria-pressed={view === v}
                  aria-label={t(`home.view.${v}`)}
                  title={t(`home.view.${v}`)}
                  onClick={() => pick(v)}
                  className={`grid size-9 place-items-center rounded ${view === v ? "bg-brand text-white" : "text-muted hover:bg-brand-subtle hover:text-brand"}`}
                >
                  <Icon className="size-4" aria-hidden />
                </button>
              );
            })}
          </div>
          <Link href="/marketplace" className="btn-secondary flex items-center gap-2">
            <ShoppingBag className="size-4" aria-hidden />
            {t("nav.marketplace")}
          </Link>
        </div>
      </div>
      <p className="mb-6 hidden text-sm text-muted sm:block">
        {t("nav.pinHint", { count: pins.length, max: MAX_PINS })}
      </p>
      {failed && (
        <p role="alert" className="mb-4 text-sm text-danger-text">
          {t("home.view.failed")}
        </p>
      )}
      {words.length > 0 && (
        <p className="sr-only" role="status">
          {sorted.length} {t("home.applications")}
        </p>
      )}
      {shown.length === 0 && (
        <p className="mb-8 text-muted">
          {t("nav.noApp", { defaultValue: "Aucune application ne correspond à « {{q}} ».", q: query })}
        </p>
      )}
      {sorted.length > 0 && view === "mosaic" && <Tiles apps={sorted} />}
      {sorted.length > 0 && view === "list" && <Rows apps={sorted} />}
      {(view === "category" || view === "alphabetical") &&
        (view === "category" ? shown : letters).map((g) => (
          <section key={g.key} className="mb-8" aria-labelledby={`cat-${g.key}`}>
            <h3
              id={`cat-${g.key}`}
              className={`mb-3 text-muted ${view === "category" ? "text-xs font-medium tracking-wide uppercase" : "text-lg font-semibold"}`}
            >
              {g.title}
            </h3>
            <Tiles apps={g.apps} />
          </section>
        ))}
    </>
  );
}
