import { createElement } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Check, Lock, Puzzle } from "lucide-react";

import { AppLogo } from "@/components/app-logo";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request, type Me } from "@/lib/api";
import { APP_ICONS } from "@/lib/app-icons";
import { APPS } from "@/lib/apps-catalog";
import { NoEntity, currentEntity } from "@/lib/entity";
import { HIDDEN_APPS, categoryOf, kindOf, labelOf, type CatalogueRow } from "@/lib/marketplace-catalogue";
import { MODULE_HREF } from "@/lib/module-routes";
import { moduleIcon } from "@/lib/record-icons";

import { Changelog, type Release } from "../changelog";
import { MarketplaceDetailActions } from "../detail-actions";
import { InstallState } from "../install-state";

type Block = { kind: "p"; text: string } | { kind: "h"; text: string } | { kind: "list" | "steps"; items: string[] };

/** GET /marketplace/<app>: the row and its sheet, read from the documents of the application. */
type Detail = CatalogueRow & {
  records: number;
  required_by: string[];
  users: string;
  features: string[];
  contents: { title: string; items: string[] }[];
  guide: { title: string; blocks: Block[] }[];
  settings: string[];
  changelog: Release[];
};

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const { t, locale } = await getT();
  return { title: labelOf({ name: id, label: id }, locale.startsWith("en"), t) };
}

function AppIcon({ name, addon, locked, big }: { name: string; addon: boolean; locked?: string; big?: boolean }) {
  const size = big ? "size-32 sm:size-36" : "size-16";
  return (
    <span className="relative block shrink-0">
      {APP_ICONS.has(name) ? (
        <AppLogo name={name} className={size} />
      ) : (
        <span className={`grid ${size} place-items-center rounded-[22%] bg-brand-subtle text-brand`}>
          {createElement(moduleIcon(name), { className: big ? "size-16" : "size-7", "aria-hidden": true })}
        </span>
      )}
      {locked && (
        <span
          className="absolute -top-1 -start-1 grid size-6 place-items-center rounded-full border-2 border-surface bg-amber-600 text-white shadow-sm"
          title={locked}
        >
          <Lock className="size-3" aria-label={locked} />
        </span>
      )}
      {addon && (
        <span
          className={`absolute -bottom-1 -end-1 grid place-items-center rounded-full border-2 border-surface bg-violet-600 text-white shadow-sm ${big ? "size-9" : "size-6"}`}
          title="Extension"
        >
          <Puzzle className={big ? "size-5" : "size-3"} aria-label="Extension" />
        </span>
      )}
    </span>
  );
}

async function AppGrid({
  rows,
  en,
  canManage,
  locked,
  narrow,
}: {
  rows: CatalogueRow[];
  en: boolean;
  canManage: boolean;
  locked?: string;
  narrow?: boolean;
}) {
  const { t } = await getT();
  return (
    <ul
      className={`grid grid-cols-2 gap-3 ${narrow ? "sm:grid-cols-4 lg:grid-cols-2" : "sm:grid-cols-3 xl:grid-cols-4"}`}
    >
      {rows.map((row) => {
        const label = labelOf(row, en, t);
        return (
          <li key={row.name} className="card flex min-w-0 flex-col items-center gap-1.5 p-3 pb-2 text-center">
            <Link
              href={`/marketplace/${row.name}`}
              className="flex w-full flex-col items-center gap-2 rounded-md outline-none hover:text-brand focus-visible:ring-2 focus-visible:ring-brand"
            >
              <AppIcon name={row.name} addon={row.kind === "addon"} locked={locked} />
              <span className="w-full text-sm leading-tight font-semibold break-words">{label}</span>
            </Link>
            <div className="mt-auto flex w-full justify-center">
              <InstallState name={row.name} label={label} installed={row.installed} canManage={canManage} en={en} />
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function Blocks({ blocks }: { blocks: Block[] }) {
  return blocks.map((b, i) => {
    if (b.kind === "h")
      return (
        <h4 key={i} className="font-semibold">
          {b.text}
        </h4>
      );
    if (b.kind === "p") return <p key={i}>{b.text}</p>;
    const List = b.kind === "steps" ? "ol" : "ul";
    return (
      <List key={i} className={`space-y-1 ps-5 ${b.kind === "steps" ? "list-decimal" : "list-disc"}`}>
        {b.items.map((item, j) => (
          <li key={j}>{item}</li>
        ))}
      </List>
    );
  });
}

function Section({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="text-lg font-semibold">{title}</h2>
      {hint && <p className="mt-0.5 text-sm text-muted">{hint}</p>}
      <div className="mt-3">{children}</div>
    </section>
  );
}

async function load(id: string) {
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const [detail, me, catalogue] = await Promise.all([
      request<Detail>("GET", `/marketplace/${encodeURIComponent(id)}?entity=${entity.id}`),
      request<Me>("GET", "/auth/me"),
      request<{ data: CatalogueRow[] }>("GET", `/marketplace?entity=${entity.id}`),
    ]);
    return { detail, me, rows: catalogue.data, error: null };
  } catch (error) {
    return { detail: null, me: null, rows: [], error };
  }
}

/** Sheet of an application: presentation on the left, then the apps of the same category and its history. */
export default async function MarketplaceDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^[a-z0-9_]+$/.test(id)) notFound();
  const { t, locale } = await getT();
  const en = locale.startsWith("en");
  const T = (fr: string, enText: string) => (en ? enText : fr);

  const { detail, me, rows, error } = await load(id);
  if (!detail || !me) return <ApiErrorState error={error instanceof NoEntity ? t("modules.title") : error} />;

  const label = labelOf(detail, en, t);
  const category = categoryOf(detail, rows, en);
  const kind = kindOf(detail.kind);
  const canManage = me.is_superuser;
  const href = MODULE_HREF[detail.name] ?? (APPS.some((a) => a.module === detail.name) ? `/apps/${detail.name}` : null);

  const byLabel = (a: CatalogueRow, b: CatalogueRow) =>
    labelOf(a, en, t).localeCompare(labelOf(b, en, t), en ? "en" : "fr");
  const others = rows.filter((r) => r.name !== detail.name && !HIDDEN_APPS.has(r.name)).sort(byLabel);
  const required = others.filter((r) => detail.requires.includes(r.name));
  const requiredBy = others.filter((r) => detail.required_by.includes(r.name) && !detail.requires.includes(r.name));
  // Add-ons of the app; for an add-on, the other add-ons of the same app.
  const addons = others.filter(
    (r) =>
      r.kind === "addon" &&
      !detail.required_by.includes(r.name) &&
      (detail.kind === "addon"
        ? detail.requires.some((name) => r.requires.includes(name))
        : r.requires.includes(detail.name)),
  );
  const sameCategory = others
    .filter((r) => kindOf(r.kind) === kind && categoryOf(r, rows, en).key === category.key)
    .slice(0, 12);

  return (
    <>
      <ControlPanel crumbs={[{ label: t("nav.marketplace"), href: "/marketplace" }, { label }]} />
      <div className="mx-auto grid max-w-[100rem] gap-6 p-4 lg:grid-cols-[minmax(0,1fr)_20rem] lg:grid-rows-[auto_minmax(32rem,1fr)] xl:grid-cols-[minmax(0,1fr)_17rem_19rem] xl:grid-rows-1">
        <div className="flex min-w-0 flex-col gap-6 lg:row-span-2 xl:row-span-1">
          <article className="card p-6">
            <div className="flex flex-col items-center gap-5 text-center sm:flex-row sm:items-start sm:text-start">
              <AppIcon name={detail.name} addon={detail.kind === "addon"} big />
              <div className="min-w-0 flex-1">
                <div className="mb-2 flex flex-wrap items-center justify-center gap-2 sm:justify-start">
                  {detail.installed && <Badge tone="success">{T("Installée", "Installed")}</Badge>}
                  {detail.number && <Badge>{T(`Application n° ${detail.number}`, `App ${detail.number}`)}</Badge>}
                  <Link
                    href={`/marketplace?category=${encodeURIComponent(category.key)}&type=${kind}`}
                    className="hover:underline"
                    title={T(`Voir la catégorie ${category.label}`, `Show ${category.label}`)}
                  >
                    <Badge>{category.label}</Badge>
                  </Link>
                </div>
                <h1 className="text-2xl font-semibold">{label}</h1>
                <p className="mt-1 text-sm text-muted">
                  {{ module: "Application", addon: T("Extension", "Add-on"), pack: "Pack" }[kind]} · v{detail.version}
                </p>
                <p className="mt-4 leading-7">{detail.description}</p>
                {detail.users && (
                  <p className="mt-3 text-sm">
                    <span className="font-semibold">{T("Pour qui : ", "Made for: ")}</span>
                    {detail.users}
                  </p>
                )}
                <div className="mt-5">
                  <MarketplaceDetailActions
                    name={detail.name}
                    label={label}
                    installed={detail.installed}
                    canManage={canManage}
                    records={detail.records}
                    requiredBy={detail.required_by}
                    href={href}
                    en={en}
                  />
                </div>
              </div>
            </div>
          </article>

          {detail.features.length > 0 && (
            <Section title={T("Fonctionnalités", "Features")}>
              <ul className="card grid gap-x-6 gap-y-2 p-5 text-sm sm:grid-cols-2">
                {detail.features.map((f) => (
                  <li key={f} className="flex gap-2">
                    <Check className="mt-0.5 size-4 shrink-0 text-success-text" aria-hidden />
                    <span>{f}</span>
                  </li>
                ))}
              </ul>
            </Section>
          )}

          {detail.contents.length > 0 && (
            <Section title={T("Ce que vous y gérez", "What you manage in it")}>
              <dl className="card grid gap-4 p-5 text-sm sm:grid-cols-2">
                {detail.contents.map((g) => (
                  <div key={g.title}>
                    <dt className="font-semibold">{g.title || T("Général", "General")}</dt>
                    <dd className="mt-1 text-muted">{g.items.join(" · ")}</dd>
                  </div>
                ))}
              </dl>
            </Section>
          )}

          {detail.guide.length > 0 && (
            <Section title={T("Comment ça marche", "How it works")}>
              <div className="card divide-y divide-line">
                {detail.guide.map((s, i) => (
                  <details key={s.title} open={i === 0} className="p-4">
                    <summary className="cursor-pointer font-semibold">{s.title}</summary>
                    <div className="mt-3 space-y-3 text-sm leading-6">
                      <Blocks blocks={s.blocks} />
                    </div>
                  </details>
                ))}
              </div>
            </Section>
          )}

          {detail.settings.length > 0 && (
            <details className="card p-4">
              <summary className="cursor-pointer font-semibold">
                {T(
                  `Réglages disponibles (${detail.settings.length})`,
                  `Available settings (${detail.settings.length})`,
                )}
              </summary>
              <ul className="mt-3 list-disc space-y-1 ps-5 text-sm">
                {detail.settings.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </details>
          )}

          {required.length > 0 && (
            <Section
              title={T("Applications obligatoires", "Required applications")}
              hint={T(
                `${label} ne fonctionne pas sans elles : elles sont installées en même temps.`,
                `${label} does not work without them: they are installed with it.`,
              )}
            >
              <AppGrid rows={required} en={en} canManage={canManage} locked={T("Obligatoire", "Required")} />
            </Section>
          )}
          {requiredBy.length > 0 && (
            <Section title={T(`Applications qui utilisent ${label}`, `Applications that use ${label}`)}>
              <AppGrid rows={requiredBy} en={en} canManage={canManage} />
            </Section>
          )}
          {addons.length > 0 && (
            <Section title={T("Extensions disponibles", "Available add-ons")}>
              <AppGrid rows={addons} en={en} canManage={canManage} />
            </Section>
          )}
        </div>

        {sameCategory.length > 0 && (
          <aside className="min-w-0">
            <h2 className="mb-3 text-lg font-semibold">
              <Link
                href={`/marketplace?category=${encodeURIComponent(category.key)}&type=${kind}`}
                className="hover:text-brand hover:underline"
              >
                {category.label}
              </Link>
            </h2>
            <AppGrid rows={sameCategory} en={en} canManage={canManage} narrow />
          </aside>
        )}

        {/* As tall as the content of the page: the panel is laid over its column, so it never makes the page longer. */}
        <aside className="relative h-[32rem] min-w-0 lg:h-auto lg:min-h-[32rem]">
          <div className="flex h-full flex-col lg:absolute lg:inset-0">
            <h2 className="mb-3 text-lg font-semibold">{T("Évolutions", "What's new")}</h2>
            <div className="min-h-0 flex-1">
              <Changelog key={detail.name} releases={detail.changelog} version={detail.version} en={en} />
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}
