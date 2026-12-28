import type { Metadata } from "next";
import { getT } from "@/i18n/server";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";
import { ApiNotFoundError } from "@/lib/outlet";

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
};

type MemberHome = { accounts: AssociationMembership[] };

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "My association" : "Mon association" };
}

function dateLabel(value: string, locale: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", {
    dateStyle: "medium",
    ...(value.includes("T") ? { timeStyle: "short" as const } : {}),
  }).format(date);
}

export default async function MemberAssociationPage() {
  const { locale } = await getT();
  const en = locale === "en";
  let home: MemberHome | null = null;
  let portalNotInstalled = false;
  try {
    home = await request<MemberHome>("GET", "/associations_portal/me");
  } catch (error) {
    if (error instanceof ApiNotFoundError) portalNotInstalled = true;
    else return <ApiErrorState error={error} />;
  }

  return (
    <>
      <ControlPanel crumbs={[{ label: en ? "My association" : "Mon association" }]} />
      <main className="mx-auto flex w-full max-w-5xl flex-col gap-5 p-4">
        <header>
          <p className="text-xs font-semibold uppercase tracking-wide text-brand">
            {en ? "Member space" : "Espace adhérent"}
          </p>
          <h1 className="mt-1 text-2xl font-semibold">{en ? "My association" : "Mon association"}</h1>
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
        ) : !home?.accounts.length ? (
          <EmptyState
            title={en ? "No active member account is linked to your login" : "Aucun compte adhérent actif n’est lié à votre connexion"}
            hint={
              en
                ? "Ask an association administrator to link your user account to your member record."
                : "Demandez à un responsable de l’association de relier votre compte utilisateur à votre fiche adhérent."
            }
          />
        ) : (
          home.accounts.map((account) => (
            <section key={`${account.association.id}-${account.membership.id}`} className="flex flex-col gap-4">
              <header className="card p-5">
                <p className="text-xs font-semibold uppercase tracking-wide text-brand">
                  {en ? "Your association" : "Votre association"}
                </p>
                <h2 className="mt-1 text-xl font-semibold">
                  {account.association.name}
                  {account.association.acronym && (
                    <span className="ms-2 text-sm font-medium text-muted">{account.association.acronym}</span>
                  )}
                </h2>
                {account.association.purpose && <p className="mt-2 text-sm text-muted">{account.association.purpose}</p>}
              </header>

              <section className="card p-4" aria-label={en ? "Your membership" : "Votre adhésion"}>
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
                <section className="card p-4">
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

                <section className="card p-4">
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

              <section className="card p-4">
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
