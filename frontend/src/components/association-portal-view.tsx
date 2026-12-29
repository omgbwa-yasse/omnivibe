"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Award,
  CalendarDays,
  CreditCard,
  FileText,
  HandHeart,
  HeartHandshake,
  IdCard,
  MessageCircle,
  UsersRound,
  Vote,
} from "lucide-react";

import { associationPortalSlug } from "@/lib/association-portal-slug";

export type AssociationMembership = {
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

type SectionId =
  | "membership"
  | "dues"
  | "card"
  | "activities"
  | "meetings"
  | "forum"
  | "elections"
  | "solidarity"
  | "volunteers"
  | "documents";

function dateLabel(value: string, locale: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", {
    dateStyle: "medium",
    ...(value.includes("T") ? { timeStyle: "short" as const } : {}),
  }).format(date);
}

export function AssociationPortalView({
  accounts,
  locale,
  showPortalLink,
}: {
  accounts: AssociationMembership[];
  locale: string;
  showPortalLink: boolean;
}) {
  const en = locale === "en";
  const router = useRouter();
  const [selectedId, setSelectedId] = useState<number>(accounts[0]?.association.id ?? 0);
  const [active, setActive] = useState<SectionId>("membership");
  const account = accounts.find((a) => a.association.id === selectedId) ?? accounts[0];
  const [selectedTopicId, setSelectedTopicId] = useState<number | null>(
    account?.forum_topics[0]?.id ?? null,
  );
  const [showNewTopic, setShowNewTopic] = useState(false);
  const [topicTitle, setTopicTitle] = useState("");
  const [topicBody, setTopicBody] = useState("");
  const [topicSubmitting, setTopicSubmitting] = useState(false);
  const [topicError, setTopicError] = useState<string | null>(null);
  const selectedTopic =
    account?.forum_topics.find((t) => t.id === selectedTopicId) ?? account?.forum_topics[0] ?? null;

  async function handleCreateTopic(e: React.FormEvent) {
    e.preventDefault();
    if (!topicTitle.trim()) return;
    setTopicSubmitting(true);
    setTopicError(null);
    try {
      const res = await fetch("/api/v1/associations_portal/forum-topics", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          association_id: account.association.id,
          title: topicTitle.trim(),
          body: topicBody.trim(),
        }),
      });
      if (!res.ok) {
        const data = (await res.json().catch(() => ({}))) as { message?: string };
        throw new Error(data.message || (en ? "Could not publish topic." : "Impossible de publier la discussion."));
      }
      setTopicTitle("");
      setTopicBody("");
      setShowNewTopic(false);
      router.refresh();
    } catch (err) {
      setTopicError(err instanceof Error ? err.message : String(err));
    } finally {
      setTopicSubmitting(false);
    }
  }

  const groups: {
    title: string;
    items: { id: SectionId; label: string; icon: typeof IdCard; count: number | null }[];
  }[] = [
    {
      title: en ? "My space" : "Mon espace",
      items: [
        { id: "membership", label: en ? "My membership" : "Mon adhésion", icon: IdCard, count: null },
        { id: "dues", label: en ? "Dues" : "Cotisations", icon: CreditCard, count: account.dues.length },
        { id: "card", label: en ? "Member card" : "Carte d’adhérent", icon: Award, count: account.cards.length },
      ],
    },
    {
      title: en ? "Association life" : "Vie associative",
      items: [
        { id: "activities", label: en ? "Activities" : "Activités", icon: CalendarDays, count: account.activities.length },
        { id: "meetings", label: en ? "Meetings" : "Réunions", icon: UsersRound, count: account.meetings.length },
        { id: "forum", label: en ? "Forum" : "Discussions", icon: MessageCircle, count: account.forum_topics.length },
      ],
    },
    {
      title: en ? "Services & Governance" : "Services & Gouvernance",
      items: [
        { id: "elections", label: en ? "Elections" : "Élections", icon: Vote, count: account.elections.length },
        { id: "solidarity", label: en ? "Solidarity" : "Solidarité", icon: HeartHandshake, count: account.solidarity_requests.length },
        { id: "volunteers", label: en ? "Volunteering" : "Bénévolat", icon: HandHeart, count: account.volunteer_missions.length },
        { id: "documents", label: en ? "Documents" : "Documents", icon: FileText, count: account.documents.length },
      ],
    },
  ];

  return (
    <div className="flex flex-col gap-5 lg:flex-row lg:items-start">
      <aside className="card w-full shrink-0 p-3 lg:sticky lg:top-20 lg:w-64">
        {accounts.length > 1 && (
          <div className="mb-4 border-b border-line pb-3">
            <label htmlFor="portal-assoc-select" className="mb-1.5 block px-1 text-xs font-semibold uppercase tracking-wide text-muted">
              {en ? "Association" : "Association"}
            </label>
            <select
              id="portal-assoc-select"
              value={account.association.id}
              onChange={(e) => setSelectedId(Number(e.target.value))}
              className="w-full rounded-lg border border-line bg-background px-2.5 py-2 text-sm font-medium focus:border-brand focus:outline-none"
            >
              {accounts.map((a) => (
                <option key={a.association.id} value={a.association.id}>
                  {a.association.name}
                </option>
              ))}
            </select>
          </div>
        )}
        <nav className="flex flex-col gap-4" aria-label={en ? "Association services" : "Services de l’association"}>
          {groups.map((group) => (
            <div key={group.title}>
              <p className="mb-1.5 px-2.5 text-xs font-semibold uppercase tracking-wide text-muted">
                {group.title}
              </p>
              <ul className="flex flex-col gap-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = active === item.id;
                  return (
                    <li key={item.id}>
                      <button
                        type="button"
                        onClick={() => setActive(item.id)}
                        className={`flex min-h-10 w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-start text-sm font-medium transition-colors ${
                          isActive
                            ? "bg-brand/10 text-brand"
                            : "text-foreground hover:bg-muted/10"
                        }`}
                      >
                        <Icon className="size-4 shrink-0" aria-hidden />
                        <span className="min-w-0 flex-1 truncate">{item.label}</span>
                        {item.count !== null && item.count > 0 && (
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-semibold tabular-nums ${
                              isActive ? "bg-brand text-white" : "bg-brand/15 text-brand"
                            }`}
                          >
                            {item.count}
                          </span>
                        )}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>
      </aside>

      <div className="min-w-0 flex-1 flex flex-col gap-4">

        {active === "membership" && (
          <section className="card p-5" aria-label={en ? "Your membership" : "Votre adhésion"}>
            <h3 className="mb-4 text-base font-semibold">{en ? "Your membership" : "Votre adhésion"}</h3>
            <dl className="grid gap-x-4 gap-y-3 text-sm sm:grid-cols-[12rem_1fr]">
              <dt className="text-muted">{en ? "Status" : "Statut"}</dt>
              <dd className="font-medium">{account.membership.status}</dd>
              <dt className="text-muted">{en ? "Member number" : "Numéro d’adhérent"}</dt>
              <dd className="font-medium tabular-nums">{account.membership.number || "—"}</dd>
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
        )}

        {active === "dues" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "My dues" : "Mes cotisations"}</h3>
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
                      <span
                        className={`block font-semibold tabular-nums ${
                          Number(due.balance) > 0 ? "text-warning" : ""
                        }`}
                      >
                        {due.balance}
                      </span>
                      <span className="text-muted">{en ? "remaining" : "reste à payer"}</span>
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">{en ? "No unpaid dues." : "Aucune cotisation impayée."}</p>
            )}
          </section>
        )}

        {active === "card" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "My member card" : "Ma carte d’adhérent"}</h3>
            {account.cards.length ? (
              account.cards.map((card) => (
                <dl key={card.id} className="grid gap-x-4 gap-y-3 text-sm sm:grid-cols-[12rem_1fr]">
                  <dt className="text-muted">{en ? "Card number" : "Numéro de carte"}</dt>
                  <dd className="font-medium tabular-nums">{card.number}</dd>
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
        )}

        {active === "activities" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "Upcoming activities" : "Activités à venir"}</h3>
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
        )}

        {active === "meetings" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "Upcoming meetings" : "Réunions à venir"}</h3>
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
        )}

        {active === "forum" && (
          <section className="card overflow-hidden">
            {!account.forum_enabled ? (
              <div className="p-5">
                <h3 className="mb-2 text-base font-semibold">{en ? "Association forum" : "Forum de l’association"}</h3>
                <p className="text-sm text-muted">
                  {en ? "The association forum is not enabled." : "Le forum associatif n’est pas activé."}
                </p>
              </div>
            ) : (
              <div className="flex min-h-[28rem] flex-col md:flex-row">
                {/* Discord-style channels / topics sidebar */}
                <div className="w-full shrink-0 border-b border-line bg-muted/5 p-3 md:w-64 md:border-b-0 md:border-e">
                  <div className="mb-3 flex items-center justify-between gap-2 px-1">
                    <span className="text-xs font-semibold uppercase tracking-wide text-muted">
                      {en ? "Channels" : "Salons"}
                    </span>
                    <button
                      type="button"
                      onClick={() => setShowNewTopic((v) => !v)}
                      className="rounded-md bg-brand px-2 py-1 text-xs font-medium text-white hover:opacity-90"
                    >
                      {showNewTopic ? (en ? "Cancel" : "Annuler") : en ? "+ New" : "+ Nouveau"}
                    </button>
                  </div>
                  {account.forum_topics.length ? (
                    <ul className="flex flex-col gap-1">
                      {account.forum_topics.map((topic) => {
                        const isSelected = !showNewTopic && selectedTopic?.id === topic.id;
                        return (
                          <li key={topic.id}>
                            <button
                              type="button"
                              onClick={() => {
                                setSelectedTopicId(topic.id);
                                setShowNewTopic(false);
                              }}
                              className={`flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-start text-sm transition-colors ${
                                isSelected
                                  ? "bg-brand/15 font-medium text-brand"
                                  : "text-foreground hover:bg-muted/10"
                              }`}
                            >
                              <span className="text-muted">#</span>
                              <span className="min-w-0 flex-1 truncate">{topic.title}</span>
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  ) : (
                    <p className="px-1 text-xs text-muted">
                      {en ? "No channels yet." : "Aucun salon pour le moment."}
                    </p>
                  )}
                </div>

                {/* Discord-style thread / message area */}
                <div className="flex min-w-0 flex-1 flex-col justify-between p-4">
                  {showNewTopic ? (
                    <form onSubmit={handleCreateTopic} className="flex flex-col gap-3">
                      <h3 className="text-base font-semibold">
                        {en ? "Create a new channel" : "Créer un nouveau salon"}
                      </h3>
                      {topicError && (
                        <p role="alert" className="text-sm text-danger">
                          {topicError}
                        </p>
                      )}
                      <input
                        type="text"
                        required
                        maxLength={200}
                        value={topicTitle}
                        onChange={(e) => setTopicTitle(e.target.value)}
                        placeholder={en ? "Channel / topic title" : "Nom du salon / sujet"}
                        className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                      />
                      <textarea
                        rows={4}
                        value={topicBody}
                        onChange={(e) => setTopicBody(e.target.value)}
                        placeholder={en ? "First message..." : "Premier message..."}
                        className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                      />
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => setShowNewTopic(false)}
                          className="btn-secondary"
                        >
                          {en ? "Cancel" : "Annuler"}
                        </button>
                        <button type="submit" disabled={topicSubmitting} className="btn-primary">
                          {topicSubmitting
                            ? en
                              ? "Publishing..."
                              : "Publication..."
                            : en
                              ? "Create channel"
                              : "Créer le salon"}
                        </button>
                      </div>
                    </form>
                  ) : selectedTopic ? (
                    <div className="flex flex-1 flex-col justify-between gap-4">
                      <div>
                        <div className="mb-4 flex items-center gap-2 border-b border-line pb-3">
                          <span className="text-lg font-bold text-muted">#</span>
                          <h3 className="text-base font-semibold">{selectedTopic.title}</h3>
                        </div>
                        <div className="flex items-start gap-3">
                          <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-brand/15 text-xs font-bold text-brand">
                            {account.association.acronym?.slice(0, 2) || "AS"}
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-baseline gap-2">
                              <span className="text-sm font-semibold">{account.association.name}</span>
                              <span className="text-xs text-muted">
                                {dateLabel(selectedTopic.created_at, locale)}
                              </span>
                            </div>
                            <p className="mt-1 whitespace-pre-line text-sm">
                              {selectedTopic.body || (en ? "No description." : "Aucune description.")}
                            </p>
                          </div>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-1 items-center justify-center text-sm text-muted">
                      {en
                        ? "Select a channel or create a new one to start discussing."
                        : "Sélectionnez un salon ou créez-en un nouveau pour discuter."}
                    </div>
                  )}
                </div>
              </div>
            )}
          </section>
        )}

        {active === "elections" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "Elections" : "Élections"}</h3>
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
        )}

        {active === "solidarity" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "My solidarity requests" : "Mes demandes de solidarité"}</h3>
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
        )}

        {active === "volunteers" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "Volunteer missions" : "Missions de bénévolat"}</h3>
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
        )}

        {active === "documents" && (
          <section className="card p-5">
            <h3 className="mb-4 text-base font-semibold">{en ? "Association documents" : "Documents de l’association"}</h3>
            {account.documents.length ? (
              <ul className="divide-y divide-line">
                {account.documents.map((document) => (
                  <li key={document.id} className="py-3 text-sm">
                    {document.url ? (
                      <a
                        href={document.url}
                        className="inline-flex min-h-9 items-center rounded-md px-2 py-1 font-medium text-brand hover:bg-brand/10 hover:underline"
                      >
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
        )}
      </div>
    </div>
  );
}
