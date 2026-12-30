"use client";

import Link from "next/link";
import { AppLogo } from "@/components/app-logo";
import { createElement, useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Import, Puzzle, Search, ShoppingBag } from "lucide-react";

import { LINKS } from "@/components/nav-links";
import { useT } from "@/i18n/client";
import { APP_ICONS } from "@/lib/app-icons";
import { moduleIcon } from "@/lib/record-icons";
import { setInstalled } from "./actions";

export type ShopApp = {
  name: string;
  label: string;
  number: number | null;
  kind: string;
  version: string;
  description: string;
  installed: boolean;
  category: string;
  categoryLabel: string;
  href: string | null;
  requires: string[];
};

type Status = "all" | "installed" | "available";
type Kind = "all" | "module" | "addon" | "pack";
const kindOf = (k: string): Exclude<Kind, "all"> => (k === "addon" ? "addon" : k.endsWith("_pack") ? "pack" : "module");

function Icon({ name, addon }: { name: string; addon: boolean }) {
  return (
    <span className="relative block">
      {APP_ICONS.has(name) ? (
        <AppLogo name={name} className="size-24" />
      ) : (
        <span className="grid size-24 shrink-0 place-items-center rounded-[22%] bg-brand-subtle text-brand">
          {createElement(moduleIcon(name), { className: "size-10", "aria-hidden": true })}
        </span>
      )}
      {addon && (
        <span
          className="absolute -bottom-1 -end-1 grid size-7 place-items-center rounded-full border-2 border-surface bg-violet-600 text-white shadow-sm"
          title="Extension"
        >
          <Puzzle className="size-3.5" aria-label="Extension" />
        </span>
      )}
    </span>
  );
}

/** Shop of the applications: search, category and status filters, install / switch off (records kept). */
export function Shop({ apps: raw, canManage, en }: { apps: ShopApp[]; canManage: boolean; en: boolean }) {
  const { t } = useT();
  // The interface name of an app that has its own screens (« Présences et congés », not the manifest's).
  const apps = useMemo(
    () =>
      raw
        .map((a) => {
          const link = a.href ? LINKS.find((l) => l.href === a.href) : undefined;
          return link ? { ...a, label: t(link.label) } : a;
        })
        .sort((x, y) => x.label.localeCompare(y.label, en ? "en" : "fr")),
    [raw, t, en],
  );
  const T = (fr: string, enText: string) => (en ? enText : fr);
  const router = useRouter();
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState<Status>("all");
  const [kind, setKind] = useState<Kind>("module");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [, start] = useTransition();

  // Every count on the page follows the selected type.
  const ofKind = useMemo(() => apps.filter((a) => kind === "all" || kindOf(a.kind) === kind), [apps, kind]);
  const categories = useMemo(() => {
    const seen = new Map<string, { label: string; n: number }>();
    for (const a of ofKind) seen.set(a.category, { label: a.categoryLabel, n: (seen.get(a.category)?.n ?? 0) + 1 });
    return [...seen].sort((x, y) => x[1].label.localeCompare(y[1].label));
  }, [ofKind]);
  const norm = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  const shown = ofKind.filter(
    (a) =>
      (!category || a.category === category) &&
      (status === "all" || (status === "installed") === a.installed) &&
      (!q || norm(`${a.label} ${a.description}`).includes(norm(q))),
  );
  const installedCount = ofKind.filter((a) => a.installed).length;
  const noun = {
    all: T("applications, extensions et packs", "apps, add-ons and packs"),
    module: T("applications", "apps"),
    addon: T("extensions", "add-ons"),
    pack: T("packs", "packs"),
  }[kind];
  const pickKind = (k: Kind) => {
    setKind(k);
    // A category without any item of the new type would leave an empty grid: back to all of them.
    if (category && !apps.some((a) => a.category === category && (k === "all" || kindOf(a.kind) === k)))
      setCategory("");
  };

  const run = (app: ShopApp, install: boolean) => {
    setBusy(app.name);
    setError("");
    start(async () => {
      const r = await setInstalled(app.name, install);
      setBusy("");
      if (!r.ok) setError(`${app.label} — ${r.message}`);
      router.refresh();
    });
  };

  const chip = (active: boolean) =>
    `rounded-full border px-3 py-1 text-sm whitespace-nowrap ${active ? "border-brand bg-brand text-white" : "border-line bg-surface hover:border-brand"}`;

  return (
    <div className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="rounded-md bg-brand-subtle p-2 text-brand">
          <ShoppingBag className="size-6" aria-hidden />
        </span>
        <div className="me-auto">
          <h1 className="text-xl font-semibold">Marketplace</h1>
          <p className="text-sm text-muted">
            {T(
              `${ofKind.length} ${noun}, dont ${installedCount} ${kind === "pack" ? "installés" : "installées"}. Désactiver une application ne supprime jamais ses données.`,
              `${ofKind.length} ${noun}, ${installedCount} installed. Switching an app off never deletes its records.`,
            )}
          </p>
        </div>
        <label className="relative">
          <span className="sr-only">{T("Rechercher une application", "Search an app")}</span>
          <Search
            className="pointer-events-none absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted"
            aria-hidden
          />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={T("Rechercher…", "Search…")}
            className="input h-9 w-64 ps-8"
          />
        </label>
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label={T("Type", "Type")}>
        {(
          [
            ["all", T("Tous les types", "All types")],
            ["module", T("Applications", "Apps")],
            ["addon", T("Extensions (add-ons)", "Add-ons")],
            ["pack", T("Packs pays et conformité", "Country and compliance packs")],
          ] as const
        )
          .filter(([k]) => k === "all" || apps.some((a) => kindOf(a.kind) === k))
          .map(([k, label]) => (
            <button
              key={k}
              type="button"
              aria-pressed={kind === k}
              className={chip(kind === k)}
              onClick={() => pickKind(k)}
            >
              {label}
              {k !== "all" && (
                <span className="ms-1 opacity-70">{apps.filter((a) => kindOf(a.kind) === k).length}</span>
              )}
            </button>
          ))}
      </div>
      <div className="flex flex-wrap gap-2" role="group" aria-label={T("État", "Status")}>
        {(
          [
            ["all", T("Toutes", "All")],
            ["installed", T("Installées", "Installed")],
            ["available", T("Non installées", "Not installed")],
          ] as const
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            aria-pressed={status === k}
            className={chip(status === k)}
            onClick={() => setStatus(k)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
        {/* Categories: a column like an app store (a list on small screens), never a long overflowing line. */}
        <label className="flex flex-col gap-1 text-sm lg:hidden">
          <span className="font-medium">{T("Catégorie", "Category")}</span>
          <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">
              {T("Toutes les catégories", "All categories")} ({ofKind.length})
            </option>
            {categories.map(([key, c]) => (
              <option key={key} value={key}>
                {c.label} ({c.n})
              </option>
            ))}
          </select>
        </label>
        <nav aria-label={T("Catégories", "Categories")} className="hidden w-60 shrink-0 lg:sticky lg:top-16 lg:block">
          <ul className="card flex flex-col p-1 text-sm">
            {[
              ["", { label: T("Toutes les catégories", "All categories"), n: ofKind.length }] as const,
              ...categories,
            ].map(([key, c]) => (
              <li key={key || "all"}>
                <button
                  type="button"
                  aria-current={category === key ? "true" : undefined}
                  onClick={() => setCategory(key)}
                  className={`flex w-full items-center gap-2 rounded px-2.5 py-1.5 text-start ${category === key ? "bg-brand-subtle font-semibold text-brand" : "hover:bg-brand-subtle"}`}
                >
                  <span className="min-w-0 flex-1 truncate" title={c.label}>
                    {c.label}
                  </span>
                  <span className="text-xs text-muted tabular-nums">{c.n}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>
        <div className="flex min-w-0 flex-1 flex-col gap-3">
          {error && (
            <p
              role="alert"
              className="rounded-md border border-danger bg-danger-subtle px-3 py-2 text-sm text-danger-text"
            >
              {error}
            </p>
          )}

          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6 2xl:grid-cols-8">
            {shown.map((a) => (
              <li key={a.name} className="card flex min-w-0 flex-col items-center gap-1.5 p-3 pb-2 text-center">
                <Link
                  href={`/marketplace/${a.name}`}
                  className="flex w-full flex-col items-center gap-2 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-brand"
                >
                  <Icon name={a.name} addon={kindOf(a.kind) === "addon"} />
                  <h2 className="w-full text-sm font-semibold leading-tight" title={a.label}>
                    {a.label}
                  </h2>
                  <p className="w-full text-xs text-muted">{a.categoryLabel}</p>
                </Link>
                <div className="mt-auto flex w-full items-center justify-center">
                  {!a.installed && canManage ? (
                    <button
                      type="button"
                      className="btn-primary text-sm"
                      disabled={busy === a.name}
                      onClick={() => run(a, true)}
                    >
                      {busy === a.name ? T("Installation…", "Installing…") : T("Installer", "Install")}
                    </button>
                  ) : a.installed ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-success-subtle px-2 py-0.5 text-xs font-medium text-success-text">
                      <Import className="size-3.5" aria-hidden />
                      {T("Installée", "Installed")}
                    </span>
                  ) : (
                    <span className="text-xs text-muted">
                      {T("Demandez à votre administrateur", "Ask your administrator")}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
          {!shown.length && <p className="card p-6 text-center text-muted">{T("Aucune application.", "No app.")}</p>}
        </div>
      </div>
    </div>
  );
}
