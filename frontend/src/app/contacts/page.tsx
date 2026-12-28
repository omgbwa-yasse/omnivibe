import type { Metadata } from "next";
import Link from "next/link";
import { AddonLink } from "@/components/addon-link";
import { Building, Plus, Search, User } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Contact, paginate, type ContactRow, type Page } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("contacts.title") };
}

type Search = { q?: string; page?: string; kind?: "person" | "company"; state?: "archived"; tag?: string };

export default async function ContactsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);

  let result: Page<ContactRow>;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    let query = Contact.where("entity", "=", entity.id);
    if (sp.kind) query = query.where("kind", "=", sp.kind);
    if (sp.q) query = query.where("q", "=", sp.q); // name, email, phone, city (accent-insensitive)
    if (sp.state) query = query.where("state", "=", sp.state);
    if (sp.tag) query = query.where("tag", "=", sp.tag);
    result = await paginate<ContactRow>(query.orderBy("name", "asc"), page);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/contacts?${p}`;
  };

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("contacts.title") }]}
        actions={
          <>
            <AddonLink addon="contacts_enrichment" href="/apps/contacts_enrichment" label="Identifiants légaux" /><AddonLink addon="contacts_consent" href="/apps/contacts_consent" label="Préférences de contact" />
            {<Link href="/contacts/new" className="btn-primary">
            <Plus className="size-4" aria-hidden /> {t("contacts.new")}
          </Link>}
          </>
        }
      >
        <form role="search" className="relative w-60">
          {sp.kind && <input type="hidden" name="kind" value={sp.kind} />}
          <label htmlFor="q" className="sr-only">
            {t("contacts.searchPlaceholder")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("contacts.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        <Pager {...result} href={(p) => href({ page: String(p) })} />
      </ControlPanel>

      <div className="px-4 pt-4">
        <nav
          aria-label={t("contacts.kindLabel")}
          className="inline-flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {(
            [
              [undefined, "common.all"],
              ["company", "contacts.companies"],
              ["person", "contacts.people"],
            ] as const
          ).map(([k, label]) => (
            <Link
              key={label}
              href={href({ kind: k, page: undefined })}
              aria-current={sp.kind === k ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${sp.kind === k ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {t(label)}
            </Link>
          ))}
        </nav>
        <nav
          aria-label={t("contacts.states.label")}
          className="ms-2 inline-flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {([undefined, "archived"] as const).map((st) => (
            <Link
              key={st ?? "active"}
              href={href({ state: st, page: undefined })}
              aria-current={sp.state === st ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${sp.state === st ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {t(st ? "contacts.states.archived" : "contacts.states.active")}
            </Link>
          ))}
        </nav>
        {sp.tag && (
          <Link
            href={href({ tag: undefined, page: undefined })}
            className="ms-2 inline-flex items-center gap-1 align-middle"
          >
            <Badge tone="brand">{t("contacts.tagFilter", { tag: sp.tag })} ✕</Badge>
            <span className="sr-only">{t("contacts.clearTag")}</span>
          </Link>
        )}
      </div>

      <div className="p-4">
        {result.rows.length === 0 ? (
          <div className="card">
            <EmptyState
              title={sp.q ? t("contacts.emptySearch", { q: sp.q }) : t("contacts.empty")}
              action={
                <Link href="/contacts/new" className="btn-primary">
                  <Plus className="size-4" aria-hidden /> {t("contacts.new")}
                </Link>
              }
            />
          </div>
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {result.rows.map((c) => {
              const Icon = c.kind === "company" ? Building : User;
              return (
                <li key={c.id}>
                  <Link
                    href={`/contacts/${c.id}`}
                    className="card flex items-start gap-3 p-4 transition-shadow duration-200 hover:shadow-md"
                  >
                    <span className="grid size-10 shrink-0 place-items-center rounded-full bg-brand-subtle text-brand">
                      <Icon className="size-5" aria-label={t(`contacts.kind.${c.kind}`)} />
                    </span>
                    <span className="min-w-0">
                      <span className="block truncate font-medium">{c.name}</span>
                      <span className="block truncate text-sm text-muted">
                        {[c.job_title, c.company_name].filter(Boolean).join(" · ") || c.email || c.city || "—"}
                      </span>
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </>
  );
}
