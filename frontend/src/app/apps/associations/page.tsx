import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, CalendarDays, IdCard, MessageCircle, Network, UsersRound } from "lucide-react";
import { redirect } from "next/navigation";

import { AssociationSwitcher } from "@/components/association-switcher";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { detail, list, schema, type Row } from "@/lib/apps";
import { modulesFor } from "@/lib/api";
import { associationContext } from "@/lib/association-context";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ApiForbiddenError } from "@/lib/outlet";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Associations" : "Espace associatif" };
}

function dateLabel(value: unknown, locale: string) {
  if (!value) return "";
  const date = new Date(String(value));
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", { dateStyle: "medium" }).format(date);
}

function Metric({
  href,
  icon: Icon,
  label,
  value,
}: {
  href: string;
  icon: typeof UsersRound;
  label: string;
  value: number;
}) {
  return (
    <Link href={href} className="card flex items-center gap-3 p-4 hover:border-brand">
      <Icon className="size-5 shrink-0 text-brand" aria-hidden />
      <span className="min-w-0">
        <span className="block text-2xl font-semibold tabular-nums">{value}</span>
        <span className="text-sm text-muted">{label}</span>
      </span>
      <ArrowRight className="ms-auto size-4 shrink-0 text-muted rtl:rotate-180" aria-hidden />
    </Link>
  );
}

export default async function AssociationsHome() {
  const { locale } = await getT();
  const en = locale === "en";
  let canManage = false;
  try {
    canManage = (await schema("associations")).rights.manage;
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect("/member/association");
    return <ApiErrorState error={error} />;
  }
  if (!canManage) redirect("/member/association");

  let entity;
  try {
    entity = await currentEntity();
    if (!entity) throw new NoEntity();
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }

  let scope: Awaited<ReturnType<typeof associationContext>>;
  let enabledModules: Awaited<ReturnType<typeof modulesFor>>;
  let counts: { members: number; sections: number; activities: number; topics: number };
  let activityRows: Row[];
  let forumRows: Row[] = [];
  let selected: Row | null = null;
  let forumError: string | null = null;

  try {
    [scope, enabledModules] = await Promise.all([associationContext(entity.id), modulesFor(entity.id)]);
    const filter = scope.selectedId ? { association_id: scope.selectedId } : {};
    const forumEnabled = enabledModules.some((module) => module.name === "associations_forum" && module.enabled !== false);
    const [members, sections, activities, forum] = await Promise.all([
      list("associations/members", { entity: entity.id, limit: 1, ...filter }),
      list("associations/sections", { entity: entity.id, limit: 1, ...filter }),
      list("associations/activities", { entity: entity.id, limit: 5, ordering: "-start", ...filter }),
      forumEnabled
        ? list("associations_forum/topics", { entity: entity.id, limit: 5, ordering: "-created_at", ...filter }).catch(
            (error: unknown) => {
              forumError = error instanceof Error ? error.message : String(error);
              return null;
            },
          )
        : Promise.resolve(null),
    ]);
    counts = {
      members: members.total,
      sections: sections.total,
      activities: activities.total,
      topics: forum?.total ?? 0,
    };
    activityRows = activities.data;
    forumRows = forum?.data ?? [];
    if (scope.selectedId) selected = await detail("associations/associations", String(scope.selectedId));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  const associationNames = new Map(scope.associations.map((association) => [association.id, association.name]));
  const forumEnabled = enabledModules.some((module) => module.name === "associations_forum" && module.enabled !== false);
  const optionalModules = new Set(
    enabledModules.filter((module) => module.enabled !== false).map((module) => module.name),
  );
  const forumHref = "/apps/associations_forum/topics";
  const links = [
    { href: "/apps/associations/members", label: en ? "Members" : "Adhérents" },
    { href: "/apps/associations/sections", label: en ? "Sections and branches" : "Sections et antennes" },
    { href: "/apps/associations/meetings", label: en ? "Meetings and assemblies" : "Réunions et assemblées" },
    { href: "/apps/associations/activities", label: en ? "Activities and projects" : "Activités et projets" },
    ...(optionalModules.has("associations_projects")
      ? [{ href: "/apps/associations_projects/links", label: en ? "Linked projects" : "Projets associatifs" }]
      : []),
    ...(optionalModules.has("associations_tasks")
      ? [{ href: "/apps/associations_tasks/links", label: en ? "Linked tasks" : "Tâches associatives" }]
      : []),
  ];

  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Associations" }]}
        actions={
          <div className="flex items-center gap-2">
            {scope.associations.length > 0 && (
              <AssociationSwitcher associations={scope.associations} selectedId={scope.selectedId} />
            )}
            <Link href="/member/association" className="btn-secondary whitespace-nowrap">
              <IdCard className="size-4" aria-hidden />
              {en ? "Member space" : "Espace adhérent"}
            </Link>
          </div>
        }
      />
      {scope.associations.length === 0 ? (
        <div className="p-4">
          <EmptyState
            title={en ? "No association yet" : "Aucune association pour le moment"}
            hint={en ? "Create an association to start managing its members, activities and meetings." : "Créez une association pour gérer ses adhérents, ses activités et ses réunions."}
            action={
              <Link href="/apps/associations/associations?new=1" className="btn-primary">
                {en ? "Create an association" : "Créer une association"}
              </Link>
            }
          />
        </div>
      ) : (
        <main className="flex flex-col gap-5 p-4">
          <section className="card flex flex-col gap-4 p-5 md:flex-row md:items-start md:justify-between">
            <div className="max-w-3xl">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-brand">
                {scope.selectedId
                  ? en
                    ? "Association workspace"
                    : "Espace de l’association"
                  : en
                    ? "Consolidated view"
                    : "Vue consolidée"}
              </p>
              <h1 className="text-2xl font-semibold">{String(selected?.name ?? (en ? "All associations" : "Toutes les associations"))}</h1>
              <p className="mt-2 text-sm text-muted">
                {scope.selectedId
                  ? String(selected?.purpose ?? (en ? "Manage members, governance, finances and activities in one place." : "Retrouvez au même endroit les adhérents, la gouvernance, les finances et les activités."))
                  : en
                    ? `${scope.associations.length} associations in this workspace. Select one above to focus the dashboard.`
                    : `${scope.associations.length} associations dans cet espace. Choisissez-en une ci-dessus pour afficher son activité.`}
              </p>
              {selected?.legal_form ? <p className="mt-2 text-sm">{String(selected.legal_form)}</p> : null}
            </div>
            {selected?.status ? <Badge tone={selected.status === "active" ? "success" : "warning"}>{String(selected.status)}</Badge> : null}
          </section>

          <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4" aria-label={en ? "Association overview" : "Aperçu de l’association"}>
            <Metric href="/apps/associations/members" icon={UsersRound} label={en ? "Members" : "Adhérents"} value={counts.members} />
            <Metric href="/apps/associations/sections" icon={Network} label={en ? "Sections and branches" : "Sections et antennes"} value={counts.sections} />
            <Metric href="/apps/associations/activities" icon={CalendarDays} label={en ? "Activities" : "Activités"} value={counts.activities} />
            {forumEnabled ? (
              <Metric href={forumHref} icon={MessageCircle} label={en ? "Forum topics" : "Sujets du forum"} value={counts.topics} />
            ) : (
              <Link href="/modules" className="card flex items-center gap-3 p-4 hover:border-brand">
                <MessageCircle className="size-5 shrink-0 text-muted" aria-hidden />
                <span className="text-sm text-muted">{en ? "Association forum not enabled" : "Forum associatif non activé"}</span>
                <ArrowRight className="ms-auto size-4 shrink-0 text-muted rtl:rotate-180" aria-hidden />
              </Link>
            )}
          </section>

          <div className="grid gap-4 xl:grid-cols-[minmax(0,1.3fr)_minmax(18rem,0.7fr)]">
            <section className="card p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-semibold">{en ? "Recent activities" : "Activités récentes"}</h2>
                <Link
                  href="/apps/associations/activities"
                  className="inline-flex min-h-9 items-center rounded-md px-2.5 py-1 text-sm font-medium text-brand hover:bg-brand/10 hover:underline"
                >
                  {en ? "View activities" : "Voir les activités"}
                </Link>
              </div>
              {activityRows.length ? (
                <ul className="divide-y divide-line">
                  {activityRows.map((row) => (
                    <li key={row.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-3 text-sm">
                      <span className="w-28 shrink-0 text-muted">{dateLabel(row.start, locale)}</span>
                      <Link href={`/apps/associations/activities/${row.id}`} className="min-w-0 flex-1 font-medium hover:text-brand">
                        {String(row.title ?? row._label ?? `#${row.id}`)}
                      </Link>
                      {!scope.selectedId && row.association_id ? (
                        <span className="text-xs text-muted">{associationNames.get(Number(row.association_id)) ?? ""}</span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="py-4 text-sm text-muted">{en ? "No activities recorded yet." : "Aucune activité enregistrée pour le moment."}</p>
              )}
            </section>

            <section className="card p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-semibold">{en ? "Association forum" : "Forum associatif"}</h2>
                {forumEnabled && (
                  <Link
                    href={forumHref}
                    className="inline-flex min-h-9 items-center rounded-md px-2.5 py-1 text-sm font-medium text-brand hover:bg-brand/10 hover:underline"
                  >
                    {en ? "Open forum" : "Ouvrir le forum"}
                  </Link>
                )}
              </div>
              {!forumEnabled ? (
                <p className="py-4 text-sm text-muted">{en ? "Enable the association forum add-on to start discussions." : "Activez l’extension Forum associatif pour lancer les discussions."}</p>
              ) : forumError ? (
                <p role="alert" className="py-4 text-sm text-danger">
                  {en ? "Forum topics could not be loaded: " : "Les sujets du forum n’ont pas pu être chargés : "}
                  {forumError}
                </p>
              ) : forumRows.length ? (
                <ul className="divide-y divide-line">
                  {forumRows.map((row) => (
                    <li key={row.id} className="py-3">
                      <Link href={`/apps/associations_forum/topics/${row.id}`} className="font-medium hover:text-brand">
                        {String(row.title ?? row._label ?? `#${row.id}`)}
                      </Link>
                      {!scope.selectedId && row.association_id ? (
                        <span className="ms-2 text-xs text-muted">{associationNames.get(Number(row.association_id)) ?? ""}</span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="py-4 text-sm text-muted">{en ? "No discussions yet." : "Aucune discussion pour le moment."}</p>
              )}
              <Link
                href="/chat"
                className="mt-3 inline-flex min-h-9 items-center gap-2 border-t border-line pt-3 text-sm font-medium text-brand hover:underline"
              >
                <MessageCircle className="size-4" aria-hidden />
                {en ? "Open organization-wide chat" : "Ouvrir la messagerie de l’entité"}
              </Link>
              <p className="mt-1 text-xs text-muted">
                {en ? "The association forum is scoped to the selected association; chat is shared across the organization." : "Le forum est limité à l’association sélectionnée ; la messagerie est partagée dans toute l’entité."}
              </p>
            </section>
          </div>

          <section className="card p-4">
            <h2 className="mb-3 font-semibold">{en ? "Go to an association service" : "Accéder à un service associatif"}</h2>
            <nav className="flex flex-wrap gap-2" aria-label={en ? "Association services" : "Services de l’association"}>
              {links.map((item) => (
                <Link key={item.href} href={item.href} className="btn-secondary">
                  {item.label}
                </Link>
              ))}
            </nav>
          </section>
        </main>
      )}
    </>
  );
}
