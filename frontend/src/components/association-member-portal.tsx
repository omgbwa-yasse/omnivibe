import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { ArrowRight, IdCard, UsersRound } from "lucide-react";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { schema } from "@/lib/apps";
import { request } from "@/lib/api";
import { associationPortalSlug } from "@/lib/association-portal-slug";
import { ApiForbiddenError, ApiNotFoundError } from "@/lib/outlet";

type AssociationMembership = {
  association: { id: number; name: string; acronym: string; purpose: string };
  membership: {
    id: number;
    number: string;
    status: string;
    category: string;
    section: string;
    admitted_on: string | null;
  };
  activities: { id: number; title: string; start: string; place: string }[];
  meetings: { id: number; title: string; starts_at: string; place: string }[];
  forum_topics: { id: number; title: string; body: string; created_at: string }[];
  forum_enabled: boolean;
  dues: { id: number; label: string; amount: string; paid: string; balance: string; due_date: string }[];
  elections: {
    id: number;
    title: string;
    starts_at: string;
    ends_at: string;
    status: string;
    election_status: string;
  }[];
  solidarity_requests: {
    id: number;
    number: string;
    kind: string;
    event_date: string;
    status: string;
    amount_granted: string;
  }[];
  volunteer_missions: {
    id: number;
    title: string;
    place: string;
    starts_on: string;
    ends_on: string | null;
    seats: number;
  }[];
  documents: { id: number; title: string; kind: string; version: string; url: string }[];
  cards: { id: number; number: string; issued_on: string; valid_until: string | null; status: string; verify_url: string }[];
};

type MemberHome = { accounts: AssociationMembership[] };

function dateLabel(value: string, locale: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", {
    dateStyle: "medium",
    ...(value.includes("T") ? { timeStyle: "short" as const } : {}),
  }).format(date);
}

export async function AssociationMemberPortal({ slug }: { slug?: string }) {
  const { locale } = await getT();
  const en = locale === "en";
  const canManage = async (module: string) => {
    try {
      return (await schema(module)).rights.manage;
    } catch (error) {
      if (error instanceof ApiForbiddenError || error instanceof ApiNotFoundError) return false;
      throw error;
    }
  };
  let canManageAssociations: boolean;
  let canManagePortal: boolean;
  try {
    [canManageAssociations, canManagePortal] = await Promise.all([
      canManage("associations"),
      canManage("associations_portal"),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  let home: MemberHome | null = null;
  let portalNotInstalled = false;
  try {
    home = await request<MemberHome>("GET", "/associations_portal/me");
  } catch (error) {
    if (error instanceof ApiNotFoundError) portalNotInstalled = true;
    else return <ApiErrorState error={error} />;
  }
  if (!slug && home?.accounts.length === 1) {
    const account = home.accounts[0];
    redirect(`/apps/associations/${associationPortalSlug(account.association.name, account.association.id)}`);
  }
  const selected = slug
    ? home?.accounts.find(
        (account) => associationPortalSlug(account.association.name, account.association.id) === slug,
      )
    : undefined;
  if (slug && !portalNotInstalled && !selected) notFound();
  const accounts = selected ? [selected] : (home?.accounts ?? []);
  const title = selected?.association.name ?? (en ? "My association" : "Mon association");

  return (
    <>
      <ControlPanel
        crumbs={
          selected
            ? [
                { label: en ? "My associations" : "Mes associations", href: "/member/association" },
                { label: selected.association.name },
              ]
            : [{ label: title }]
        }
      />
      <main className="mx-auto flex w-full max-w-5xl flex-col gap-5 p-4">
        <header>
          <p className="text-xs font-semibold uppercase tracking-wide text-brand">
            {en ? "Member space" : "Espace adhérent"}
          </p>
          <h1 className="mt-1 text-2xl font-semibold">{title}</h1>
          <p className="mt-2 text-sm text-muted">
            {en
              ? "Your membership, association activities, meetings and discussions."
              : "Votre adhésion, les activités, les réunions et les discussions de votre association."}
          </p>
        </header>

        {portalNotInstalled ? (
          <EmptyState
            title={en ? "The member portal is not enabled" : "Le portail adhérent n’est pas activé"}
            hint={
              en
                ? "Ask your association administrator to enable the Association member portal add-on."
                : "Demandez à l’administrateur de votre association d’activer l’extension Portail adhérent associatif."
            }
          />
        ) : !accounts.length ? (
          <EmptyState
            title={en ? "No active member account is linked to your login" : "Aucun compte adhérent actif n’est lié à votre connexion"}
            hint={
              canManageAssociations
                ? en
                  ? "You are signed in with association-management access, but this login is not linked to a member record. Switching organizations does not create that link. The user account and member record must share an email address; add one under Users first if the login has none."
                  : "Votre compte peut gérer les associations, mais il n’est relié à aucune fiche adhérent. Changer d’organisation ne crée pas ce lien. Le compte utilisateur et la fiche doivent avoir la même adresse e-mail; si le compte n’en a pas, ajoutez-en une dans Utilisateurs."
                : en
                  ? "Ask an association administrator to link your user account to your member record. Switching organizations does not create that link."
                  : "Demandez à un responsable de relier votre compte à votre fiche adhérent. Changer d’organisation ne crée pas ce lien."
            }
            action={
              canManageAssociations || canManagePortal ? (
                <div className="flex flex-wrap justify-center gap-2">
                  {canManagePortal && (
                    <Link href="/apps/associations_portal/accounts" className="btn-primary">
                      <IdCard className="size-4" aria-hidden />
                      {en ? "Link a member account" : "Lier un compte adhérent"}
                    </Link>
                  )}
                  {canManageAssociations && (
                    <Link href="/apps/associations" className="btn-secondary">
                      <UsersRound className="size-4" aria-hidden />
                      {en ? "Open association management" : "Ouvrir la gestion des associations"}
                      <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                    </Link>
                  )}
                </div>
              ) : null
            }
          />
        ) : (
          accounts.map((account) => (
              <section key={`${account.association.id}-${account.membership.id}`} className="flex flex-col gap-4">
                <nav className="card flex flex-wrap gap-2 p-3" aria-label={en ? "Association services" : "Services de l’association"}>
                  {[
                    ["membership", en ? "My membership" : "Mon adhésion"],
                    ["dues", en ? "Dues" : "Cotisations"],
                    ["activities", en ? "Activities" : "Activités"],
                    ["meetings", en ? "Meetings" : "Réunions"],
                    ["forum", en ? "Forum" : "Discussions"],
                    ["elections", en ? "Elections" : "Élections"],
                    ["solidarity", en ? "Solidarity" : "Solidarité"],
                    ["volunteers", en ? "Volunteering" : "Bénévolat"],
                    ["documents", en ? "Documents" : "Documents"],
                    ["card", en ? "Member card" : "Carte d’adhérent"],
                  ].map(([section, label]) => (
                    <a key={section} href={`#portal-${section}-${account.association.id}`} className="btn-secondary">
                      {label}
                    </a>
                  ))}
                </nav>

              <header className="card p-5">
                <p className="text-xs font-semibold uppercase tracking-wide text-brand">
                  {en ? "Your association" : "Votre association"}
                </p>
                <div className="mt-1 flex flex-wrap items-start justify-between gap-3">
                  <h2 className="text-xl font-semibold">
                    {account.association.name}
                    {account.association.acronym && (
                      <span className="ms-2 text-sm font-medium text-muted">{account.association.acronym}</span>
                    )}
                  </h2>
                  {!slug && (
                    <Link
                      href={`/apps/associations/${associationPortalSlug(account.association.name, account.association.id)}`}
                      className="btn-secondary whitespace-nowrap"
                    >
                      {en ? "Open association portal" : "Ouvrir le portail"}
                      <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
                    </Link>
                  )}
                </div>
                {account.association.purpose && <p className="mt-2 text-sm text-muted">{account.association.purpose}</p>}
              </header>

              <section
                id={`portal-membership-${account.association.id}`}
                className="card scroll-mt-24 p-4"
                aria-label={en ? "Your membership" : "Votre adhésion"}
              >
                <h3 className="mb-3 font-semibold">{en ? "Your membership" : "Votre adhésion"}</h3>
                <dl className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[10rem_1fr]">
                  <dt className="text-muted">{en ? "Status" : "Statut"}</dt>
                  <dd>{account.membership.status}</dd>
                  <dt className="text-muted">{en ? "Member number" : "Numéro d’adhérent"}</dt>
                  <dd>{account.membership.number || "—"}</dd>
                  <dt className="text-muted">{en ? "Category" : "Catégorie"}</dt>
                  <dd>{account.membership.category}</dd>
                  {account.membership.section && (
                    <>
                      <dt className="text-muted">{en ? "Section / level" : "Section / niveau"}</dt>
                      <dd>{account.membership.section}</dd>
                    </>
                  )}
                  {account.membership.admitted_on && (
                    <>
                      <dt className="text-muted">{en ? "Admitted on" : "Adhérent depuis le"}</dt>
                      <dd>{dateLabel(account.membership.admitted_on, locale)}</dd>
                    </>
                  )}
                </dl>
              </section>

              <div className="grid gap-4 lg:grid-cols-2">
                <section id={`portal-activities-${account.association.id}`} className="card scroll-mt-24 p-4">
                  <h3 className="mb-3 font-semibold">{en ? "Upcoming activities" : "Activités à venir"}</h3>
                  {account.activities.length ? (
                    <ul className="divide-y divide-line">
                      {account.activities.map((activity) => (
                        <li key={activity.id} className="py-3 text-sm">
                          <p className="font-medium">{activity.title}</p>
                          <p className="mt-1 text-muted">
                            {dateLabel(activity.start, locale)}
                            {activity.place && ` · ${activity.place}`}
                          </p>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-muted">{en ? "No upcoming activities." : "Aucune activité à venir."}</p>
                  )}
                </section>

                <section id={`portal-meetings-${account.association.id}`} className="card scroll-mt-24 p-4">
                  <h3 className="mb-3 font-semibold">{en ? "Upcoming meetings" : "Réunions à venir"}</h3>
                  {account.meetings.length ? (
                    <ul className="divide-y divide-line">
                      {account.meetings.map((meeting) => (
                        <li key={meeting.id} className="py-3 text-sm">
                          <p className="font-medium">{meeting.title}</p>
                          <p className="mt-1 text-muted">
                            {dateLabel(meeting.starts_at, locale)}
                            {meeting.place && ` · ${meeting.place}`}
                          </p>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-muted">{en ? "No upcoming meetings." : "Aucune réunion à venir."}</p>
                  )}
                </section>
              </div>

              <section id={`portal-dues-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "My dues" : "Mes cotisations"}</h3>
                {account.dues.length ? (
                  <ul className="divide-y divide-line">
                    {account.dues.map((due) => (
                      <li key={due.id} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                        <span>
                          <span className="block font-medium">{due.label}</span>
                          <span className="text-muted">
                            {en ? "Due" : "Échéance"} {dateLabel(due.due_date, locale)}
                          </span>
                        </span>
                        <span className="text-end">
                          <span className="block font-medium">{due.balance}</span>
                          <span className="text-muted">{en ? "remaining" : "reste à payer"}</span>
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No unpaid dues." : "Aucune cotisation impayée."}</p>
                )}
              </section>

              <section id={`portal-elections-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "Elections" : "Élections"}</h3>
                {account.elections.length ? (
                  <ul className="divide-y divide-line">
                    {account.elections.map((election) => (
                      <li key={election.id} className="py-3 text-sm">
                        <p className="font-medium">{election.title}</p>
                        <p className="mt-1 text-muted">
                          {dateLabel(election.starts_at, locale)} – {dateLabel(election.ends_at, locale)}
                        </p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No open online election." : "Aucun scrutin en ligne ouvert."}</p>
                )}
              </section>

              <section id={`portal-solidarity-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "My solidarity requests" : "Mes demandes de solidarité"}</h3>
                {account.solidarity_requests.length ? (
                  <ul className="divide-y divide-line">
                    {account.solidarity_requests.map((request) => (
                      <li key={request.id} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                        <span>
                          <span className="block font-medium">{request.kind}</span>
                          <span className="text-muted">
                            {request.number || "—"} · {dateLabel(request.event_date, locale)}
                          </span>
                        </span>
                        <span className="text-muted">{request.status}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No solidarity requests." : "Aucune demande de solidarité."}</p>
                )}
              </section>

              <section id={`portal-volunteers-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "Volunteer missions" : "Missions de bénévolat"}</h3>
                {account.volunteer_missions.length ? (
                  <ul className="divide-y divide-line">
                    {account.volunteer_missions.map((mission) => (
                      <li key={mission.id} className="py-3 text-sm">
                        <p className="font-medium">{mission.title}</p>
                        <p className="mt-1 text-muted">
                          {dateLabel(mission.starts_on, locale)}
                          {mission.place && ` · ${mission.place}`}
                          {mission.seats > 0 && ` · ${mission.seats} ${en ? "places" : "places"}`}
                        </p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No open volunteer missions." : "Aucune mission ouverte."}</p>
                )}
              </section>

              <section id={`portal-documents-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "Association documents" : "Documents de l’association"}</h3>
                {account.documents.length ? (
                  <ul className="divide-y divide-line">
                    {account.documents.map((document) => (
                      <li key={document.id} className="py-3 text-sm">
                        {document.url ? (
                          <a href={document.url} className="font-medium text-brand hover:underline">
                            {document.title}
                          </a>
                        ) : (
                          <span className="font-medium">{document.title}</span>
                        )}
                        <span className="ms-2 text-muted">
                          {document.kind} · {document.version}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No published documents." : "Aucun document publié."}</p>
                )}
              </section>

              <section id={`portal-card-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "My member card" : "Ma carte d’adhérent"}</h3>
                {account.cards.length ? (
                  account.cards.map((card) => (
                    <dl key={card.id} className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[10rem_1fr]">
                      <dt className="text-muted">{en ? "Card number" : "Numéro de carte"}</dt>
                      <dd>{card.number}</dd>
                      <dt className="text-muted">{en ? "Issued on" : "Émise le"}</dt>
                      <dd>{dateLabel(card.issued_on, locale)}</dd>
                      <dt className="text-muted">{en ? "Valid until" : "Valable jusqu’au"}</dt>
                      <dd>{card.valid_until ? dateLabel(card.valid_until, locale) : "—"}</dd>
                      <dt className="text-muted">{en ? "Status" : "Statut"}</dt>
                      <dd>{card.status}</dd>
                    </dl>
                  ))
                ) : (
                  <p className="text-sm text-muted">{en ? "No member card has been issued." : "Aucune carte n’a été émise."}</p>
                )}
              </section>

              <section id={`portal-forum-${account.association.id}`} className="card scroll-mt-24 p-4">
                <h3 className="mb-3 font-semibold">{en ? "Association forum" : "Forum de l’association"}</h3>
                {!account.forum_enabled ? (
                  <p className="text-sm text-muted">
                    {en ? "The association forum is not enabled." : "Le forum associatif n’est pas activé."}
                  </p>
                ) : account.forum_topics.length ? (
                  <ul className="divide-y divide-line">
                    {account.forum_topics.map((topic) => (
                      <li key={topic.id} className="py-3">
                        <p className="font-medium">{topic.title}</p>
                        {topic.body && <p className="mt-1 whitespace-pre-line text-sm text-muted">{topic.body}</p>}
                        <p className="mt-1 text-xs text-muted">{dateLabel(topic.created_at, locale)}</p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted">{en ? "No discussions yet." : "Aucune discussion pour le moment."}</p>
                )}
              </section>
            </section>
          ))
        )}
      </main>
    </>
  );
}
