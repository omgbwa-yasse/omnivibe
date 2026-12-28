import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Puzzle } from "lucide-react";

import { AppLogo } from "@/components/app-logo";
import { APP_ICONS } from "@/lib/app-icons";
import { moduleIcon } from "@/lib/record-icons";
import { createElement } from "react";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request, type Me } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { ADDON_NAMES } from "@/lib/addon-names";
import { MODULE_HREF } from "@/lib/module-routes";

import { MarketplaceDetailActions } from "../detail-actions";

type Detail = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  category: string;
  version: string;
  description: string;
  installed: boolean;
  requires: string[];
  records: number;
  required_by: string[];
};

type CatalogueRow = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  category: string;
  version: string;
  description: string;
  installed: boolean;
  requires: string[];
};

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  return { title: (await params).id };
}

export default async function MarketplaceDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^[a-z_]+$/.test(id)) notFound();
  const { t, locale } = await getT();
  const en = locale.startsWith("en");

  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const [detail, me, catalogue] = await Promise.all([
      request<Detail>("GET", `/marketplace/${encodeURIComponent(id)}?entity=${entity.id}`),
      request<Me>("GET", "/auth/me"),
      request<{ data: CatalogueRow[] }>("GET", `/marketplace?entity=${entity.id}`),
    ]);
    const app = APPS.find((a) => a.module === detail.name);
    const named = ADDON_NAMES[detail.name];
    const label = app ? (en ? app.en : app.fr) : named ? named[en ? 1 : 0] : detail.label;
    const group = app ? APP_GROUPS.find((g) => g.id === app.group) : undefined;
    const category = group ? (en ? group.en : group.fr) : detail.category;
    const href =
      MODULE_HREF[detail.name] ?? (APPS.some((a) => a.module === detail.name) ? `/apps/${detail.name}` : null);

    const labelOf = (row: CatalogueRow) => {
      const listed = APPS.find((a) => a.module === row.name);
      if (listed) return en ? listed.en : listed.fr;
      const named = ADDON_NAMES[row.name];
      return named ? named[en ? 1 : 0] : row.label;
    };
    const categoryKeyOf = (row: CatalogueRow): string => {
      if (!row.category && row.kind === "addon") {
        const parent = catalogue.data.find((x) => x.name === row.requires[0]);
        if (parent) return categoryKeyOf(parent);
      }
      const listed = APPS.find((a) => a.module === row.name);
      if (listed) return listed.group;
      return row.category || "other";
    };

    const rowsByName = new Map(catalogue.data.map((row) => [row.name, row]));
    const currentCategoryKey = categoryKeyOf({ ...detail, requires: detail.requires } as CatalogueRow);
    const linkedNames = [...new Set([...detail.requires, ...detail.required_by])].filter(
      (name) => name !== detail.name,
    );
    const linked = linkedNames.map((name) => rowsByName.get(name)).filter((row): row is CatalogueRow => Boolean(row));
    const availableVariants =
      detail.kind === "addon"
        ? catalogue.data
            .filter((row) => row.kind === "addon" && row.name !== detail.name && !row.installed)
            .filter((row) => detail.requires.some((requirement) => row.requires.includes(requirement)))
            .sort((a, b) => labelOf(a).localeCompare(labelOf(b), en ? "en" : "fr"))
        : catalogue.data
            .filter((row) => row.kind === "addon" && !row.installed)
            .filter((row) => row.requires.includes(detail.name))
            .sort((a, b) => labelOf(a).localeCompare(labelOf(b), en ? "en" : "fr"));
    const sameCategory = catalogue.data
      .filter((row) => row.name !== detail.name && categoryKeyOf(row) === currentCategoryKey)
      .filter((row) => row.name !== "ai_shell" && row.name !== "ai_gateway")
      .sort((a, b) => labelOf(a).localeCompare(labelOf(b), en ? "en" : "fr"))
      .slice(0, 12);
    const suggestions = catalogue.data
      .filter((row) => !row.installed && row.name !== detail.name)
      .filter((row) => row.name !== "ai_shell" && row.name !== "ai_gateway")
      .sort((a, b) => labelOf(a).localeCompare(labelOf(b), en ? "en" : "fr"))
      .slice(0, 12);

    const AppCard = ({ row }: { row: CatalogueRow }) => {
      const appLabel = labelOf(row);
      return (
        <Link
          href={`/marketplace/${row.name}`}
          className="card flex min-w-0 flex-col items-center gap-2 p-3 text-center hover:border-brand"
        >
          <span className="relative block">
            {APP_ICONS.has(row.name) ? (
              <AppLogo name={row.name} className="size-20" />
            ) : (
              <span className="grid size-20 shrink-0 place-items-center rounded-[22%] bg-brand-subtle text-brand">
                {createElement(moduleIcon(row.name), { className: "size-8", "aria-hidden": true })}
              </span>
            )}
            {row.kind === "addon" && (
              <span
                className="absolute -bottom-1 -end-1 grid size-6 place-items-center rounded-full border-2 border-surface bg-violet-600 text-white shadow-sm"
                title="Extension"
              >
                <Puzzle className="size-3" aria-label="Extension" />
              </span>
            )}
          </span>
          <span className="w-full text-sm font-semibold leading-tight">{appLabel}</span>
        </Link>
      );
    };

    return (
      <>
        <ControlPanel crumbs={[{ label: t("nav.marketplace"), href: "/marketplace" }, { label }]} />
        <div className="p-4">
          <article className="card mx-auto max-w-4xl p-6">
            <div className="flex flex-col items-center gap-5 text-center sm:flex-row sm:items-start sm:text-start">
              <span className="relative block shrink-0">
                {APP_ICONS.has(detail.name) ? (
                  <AppLogo name={detail.name} className="size-32 sm:size-40" />
                ) : (
                  <span className="grid size-32 shrink-0 place-items-center rounded-[22%] bg-brand-subtle text-brand sm:size-40">
                    {createElement(moduleIcon(detail.name), { className: "size-16", "aria-hidden": true })}
                  </span>
                )}
                {detail.kind === "addon" && (
                  <span
                    className="absolute -bottom-2 -end-2 grid size-10 place-items-center rounded-full border-4 border-surface bg-violet-600 text-white shadow-sm"
                    title="Extension"
                  >
                    <Puzzle className="size-5" aria-label="Extension" />
                  </span>
                )}
              </span>
              <div className="min-w-0 flex-1">
                <div className="mb-2 flex flex-wrap items-center justify-center gap-2 sm:justify-start">
                  {detail.installed && <Badge tone="success">{en ? "Installed" : "Installée"}</Badge>}
                  {detail.number && <Badge>{en ? `App ${detail.number}` : `Application n° ${detail.number}`}</Badge>}
                  <Badge>{category}</Badge>
                </div>
                <h1 className="text-2xl font-semibold">{label}</h1>
                <p className="mt-1 text-sm text-muted">
                  {detail.kind === "addon" ? (en ? "Add-on" : "Extension") : en ? "Application" : "Application"} · v
                  {detail.version}
                </p>
                {detail.description && (
                  <p className="mt-4 whitespace-pre-line text-sm leading-6">{detail.description}</p>
                )}
                <div className="mt-5">
                  <MarketplaceDetailActions
                    name={detail.name}
                    label={label}
                    installed={detail.installed}
                    canManage={me.is_superuser}
                    records={detail.records}
                    requiredBy={detail.required_by}
                    href={href}
                    en={en}
                  />
                </div>
              </div>
            </div>
          </article>

          {availableVariants.length > 0 && (
            <section className="mx-auto mt-6 max-w-4xl">
              <h2 className="mb-3 text-lg font-semibold">{en ? "Available variants" : "Variantes disponibles"}</h2>
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {availableVariants.map((row) => (
                  <li key={row.name}>
                    <AppCard row={row} />
                  </li>
                ))}
              </ul>
            </section>
          )}

          {linked.length > 0 && (
            <section className="mx-auto mt-6 max-w-4xl">
              <h2 className="mb-3 text-lg font-semibold">{en ? "Linked applications" : "Applications liées"}</h2>
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {linked.map((row) => (
                  <li key={row.name}>
                    <AppCard row={row} />
                  </li>
                ))}
              </ul>
            </section>
          )}

          {sameCategory.length > 0 && (
            <section className="mx-auto mt-6 max-w-4xl">
              <h2 className="mb-3 text-lg font-semibold">
                {en ? `More in ${category}` : `Applications de la catégorie ${category}`}
              </h2>
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {sameCategory.map((row) => (
                  <li key={row.name}>
                    <AppCard row={row} />
                  </li>
                ))}
              </ul>
            </section>
          )}

          {suggestions.length > 0 && (
            <section className="mx-auto mt-6 max-w-4xl">
              <h2 className="mb-3 text-lg font-semibold">
                {en ? "Suggested applications" : "Applications suggérées à installer"}
              </h2>
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
                {suggestions.map((row) => (
                  <li key={row.name}>
                    <AppCard row={row} />
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </>
    );
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("modules.title") : error} />;
  }
}
