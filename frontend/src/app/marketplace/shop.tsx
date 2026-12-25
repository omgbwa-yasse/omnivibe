"use client";

import Link from "next/link";
import { AppLogo } from "@/components/app-logo";
import { createElement, useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Check, Search, ShoppingBag } from "lucide-react";

import { LINKS } from "@/components/nav-links";
import { useT } from "@/i18n/client";
import { APP_ICONS } from "@/lib/app-icons";
import { moduleIcon } from "@/lib/record-icons";

import { appDetail, setInstalled, type AppDetail } from "./actions";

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

function Icon({ name }: { name: string }) {
  if (APP_ICONS.has(name)) {
    return <AppLogo name={name} className="size-12" />;
  }
  return (
    <span className="grid size-12 shrink-0 place-items-center rounded-xl bg-brand-subtle text-brand">
      {createElement(moduleIcon(name), { className: "size-6", "aria-hidden": true })}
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
  const [kind, setKind] = useState<Kind>("all");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [confirm, setConfirm] = useState<{ app: ShopApp; detail: AppDetail } | null>(null);
  const [, start] = useTransition();

  const categories = useMemo(() => {
    const seen = new Map<string, { label: string; n: number }>();
    for (const a of apps) seen.set(a.category, { label: a.categoryLabel, n: (seen.get(a.category)?.n ?? 0) + 1 });
    return [...seen].sort((x, y) => x[1].label.localeCompare(y[1].label));
  }, [apps]);
  const norm = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  const shown = apps.filter(
    (a) =>
      (!category || a.category === category) &&
      (kind === "all" || kindOf(a.kind) === kind) &&
      (status === "all" || (status === "installed") === a.installed) &&
      (!q || norm(`${a.label} ${a.description}`).includes(norm(q))),
  );
  const installedCount = apps.filter((a) => a.installed).length;

  const run = (app: ShopApp, install: boolean) => {
    setBusy(app.name);
    setError("");
    start(async () => {
      const r = await setInstalled(app.name, install);
      setBusy("");
      setConfirm(null);
      if (!r.ok) setError(`${app.label} — ${r.message}`);
      router.refresh();
    });
  };
  const askOff = (app: ShopApp) => {
    setBusy(app.name);
    setError("");
    start(async () => {
      const r = await appDetail(app.name);
      setBusy("");
      if (r.ok) setConfirm({ app, detail: r.detail });
      else setError(`${app.label} — ${r.message}`);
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
              `${apps.length} applications, dont ${installedCount} installées. Désactiver une application ne supprime jamais ses données.`,
              `${apps.length} apps, ${installedCount} installed. Switching an app off never deletes its records.`,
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
              onClick={() => setKind(k)}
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
              {T("Toutes les catégories", "All categories")} ({apps.length})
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
              ["", { label: T("Toutes les catégories", "All categories"), n: apps.length }] as const,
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

          <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {shown.map((a) => (
              <li key={a.name} className="card flex flex-col gap-3 p-4">
                <div className="flex items-start gap-3">
                  <Icon name={a.name} />
                  <div className="min-w-0">
                    <h2 className="truncate font-semibold" title={a.label}>
                      {a.label}
                    </h2>
                    <p className="text-xs text-muted">
                      {a.categoryLabel}
                      {a.number ? ` · n° ${a.number}` : ""} · v{a.version}
                    </p>
                  </div>
                </div>
                <p className="line-clamp-3 flex-1 text-sm text-muted">{a.description}</p>
                {a.requires.length > 0 && (
                  <p className="text-xs text-muted">
                    {kindOf(a.kind) === "addon" ? T("Relie", "Links") : T("Nécessite", "Requires")} :{" "}
                    {a.requires.join(", ")}
                  </p>
                )}
                <div className="flex items-center gap-2">
                  {a.installed ? (
                    <>
                      <span className="inline-flex items-center gap-1 rounded-full bg-success-subtle px-2 py-0.5 text-xs font-medium text-success-text">
                        <Check className="size-3.5" aria-hidden /> {T("Installée", "Installed")}
                      </span>
                      {a.href && (
                        <Link href={a.href} className="ms-auto text-sm font-medium text-brand hover:underline">
                          {T("Ouvrir", "Open")}
                        </Link>
                      )}
                      {canManage && (
                        <button
                          type="button"
                          className={`btn-secondary text-sm ${a.href ? "" : "ms-auto"}`}
                          disabled={busy === a.name}
                          onClick={() => askOff(a)}
                        >
                          {T("Désactiver", "Switch off")}
                        </button>
                      )}
                    </>
                  ) : canManage ? (
                    <button
                      type="button"
                      className="btn-primary ms-auto text-sm"
                      disabled={busy === a.name}
                      onClick={() => run(a, true)}
                    >
                      {busy === a.name ? T("Installation…", "Installing…") : T("Installer", "Install")}
                    </button>
                  ) : (
                    <span className="ms-auto text-xs text-muted">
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

      {confirm && (
        <div className="fixed inset-0 z-[1050] grid place-items-center bg-black/40 p-4" role="presentation">
          <div role="alertdialog" aria-modal="true" aria-labelledby="off-title" className="card w-full max-w-md p-5">
            <h2 id="off-title" className="mb-2 text-lg font-semibold">
              {T("Désactiver", "Switch off")} {confirm.app.label} ?
            </h2>
            {confirm.detail.required_by.length > 0 ? (
              <p className="text-sm">
                {T(
                  "Impossible pour l'instant : d'autres applications installées en ont besoin :",
                  "Not possible yet: other installed apps need it:",
                )}{" "}
                <strong>
                  {confirm.detail.required_by.map((n) => apps.find((x) => x.name === n)?.label ?? n).join(", ")}
                </strong>
                .
              </p>
            ) : (
              <p className="text-sm">
                {confirm.detail.records > 0
                  ? T(
                      `Cette application contient ${confirm.detail.records.toLocaleString("fr-FR")} fiche(s). Elles seront conservées et retrouvées à la réactivation.`,
                      `This app holds ${confirm.detail.records.toLocaleString("en-GB")} record(s). They are kept and come back when it is switched on again.`,
                    )
                  : T("Cette application ne contient aucune fiche.", "This app holds no record.")}{" "}
                {T(
                  "Elle disparaîtra de l'accueil pour tous les utilisateurs de l'entité.",
                  "It leaves the home page for every user of the entity.",
                )}
              </p>
            )}
            <div className="mt-4 flex justify-end gap-2">
              <button type="button" className="btn-secondary" onClick={() => setConfirm(null)} autoFocus>
                {T("Annuler", "Cancel")}
              </button>
              {confirm.detail.required_by.length === 0 && (
                <button
                  type="button"
                  className="btn-primary bg-danger"
                  disabled={busy === confirm.app.name}
                  onClick={() => run(confirm.app, false)}
                >
                  {T("Désactiver", "Switch off")}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
