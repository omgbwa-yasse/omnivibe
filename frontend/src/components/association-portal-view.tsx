"use client";

import { useState, useTransition } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Award,
  CalendarDays,
  ClipboardList,
  CreditCard,
  FileText,
  HandHeart,
  HeartHandshake,
  IdCard,
  MessageCircle,
  Settings2,
  UsersRound,
  Vote,
} from "lucide-react";

import { associationPortalSlug } from "@/lib/association-portal-slug";
import { createForumTopic } from "@/app/association/[slug]/forum-actions";
import { memberAction } from "@/app/association/[slug]/member-actions";
import { AssociationBallot, type Ballot } from "@/components/association-ballot";
import { AssociationForumThread } from "@/components/association-forum-thread";
import { DocumentViewerButton } from "@/components/document-viewer";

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
  activities: {
    id: number;
    title: string;
    start: string;
    place: string;
    registered: boolean;
    registrations: number;
  }[];
  meetings: { id: number; title: string; starts_at: string; place: string; reply: "present" | "absent" | null }[];
  forum_topics: { id: number; title: string; body: string; created_at: string }[];
  forum_enabled: boolean;
  /** Parts of the association this member manages (profiles and delegations). */
  management?: { areas: string[]; can_delegate: boolean };
  dues: { id: number; label: string; amount: string; paid: string; balance: string; due_date: string }[];
  /** Promises waiting for the treasurer, or declined; the accepted ones are among the dues. */
  dues_pledges: {
    id: number;
    label: string;
    amount: string;
    due_date: string;
    status: "pending" | "declined";
    reason: string;
  }[];
  elections: Ballot[];
  aid_kinds: { id: number; name: string }[];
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
    /** null: no limit. */
    seats_left: number | null;
    application: "pending" | "accepted" | "declined" | "withdrawn" | null;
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
  // A date without time is a local day, not midnight UTC (which is the day before in the Americas).
  const date = new Date(value.includes("T") ? value : `${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "fr-FR", {
    dateStyle: "medium",
    ...(value.includes("T") ? { timeStyle: "short" as const } : {}),
  }).format(date);
}

export function AssociationPortalView({
  accounts,
  locale,
  canAdmin = false,
}: {
  accounts: AssociationMembership[];
  locale: string;
  /** The signed-in person also administers the associations (structure, accounts, rights). */
  canAdmin?: boolean;
}) {
  const en = locale === "en";
  const router = useRouter();
  const [selectedId, setSelectedId] = useState<number>(accounts[0]?.association.id ?? 0);
  const [active, setActive] = useState<SectionId>("membership");
  const account = accounts.find((a) => a.association.id === selectedId) ?? accounts[0];
  const manages = (account?.management?.areas.length ?? 0) > 0;
  const [selectedTopicId, setSelectedTopicId] = useState<number | null>(
    account?.forum_topics[0]?.id ?? null,
  );
  const [showNewTopic, setShowNewTopic] = useState(false);
  const [topicTitle, setTopicTitle] = useState("");
  const [topicBody, setTopicBody] = useState("");
  const [topicSubmitting, setTopicSubmitting] = useState(false);
  const [topicError, setTopicError] = useState<string | null>(null);

  const [showEngageDue, setShowEngageDue] = useState(false);
  const [dueLabel, setDueLabel] = useState("");
  const [dueAmount, setDueAmount] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [duePeriod, setDuePeriod] = useState("monthly");

  const [profilePhone, setProfilePhone] = useState("");
  const [profileEmail, setProfileEmail] = useState("");
  const [profileProfession, setProfileProfession] = useState("");

  const [electionFilter, setElectionFilter] = useState<Ballot["phase"]>("open");
  const [acting, startAction] = useTransition();

  const [showAidForm, setShowAidForm] = useState(false);
  const [aidKind, setAidKind] = useState("");
  const [aidDate, setAidDate] = useState("");
  const [actionFeedback, setActionFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const selectedTopic =
    account?.forum_topics.find((t) => t.id === selectedTopicId) ?? account?.forum_topics[0] ?? null;

  /** Saves an action of the member; the page is then re-read, so the screen shows what is stored. */
  function act(
    kind: Parameters<typeof memberAction>[0],
    data: Record<string, unknown>,
    success: string,
    done?: () => void,
  ) {
    setActionFeedback(null);
    startAction(async () => {
      const { error } = await memberAction(kind, account.membership.id, data);
      setActionFeedback(error ? { type: "error", text: error } : { type: "success", text: success });
      if (!error) done?.();
    });
  }

  function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    act(
      "profile",
      {
        ...(profilePhone ? { phone: profilePhone } : {}),
        ...(profileEmail ? { email: profileEmail } : {}),
        ...(profileProfession ? { profession: profileProfession } : {}),
      },
      en ? "Information updated." : "Informations mises à jour.",
    );
  }

  function handleParticipateActivity(activityId: number, cancel: boolean) {
    act(
      "activity",
      { activity_id: activityId, cancel },
      cancel
        ? en ? "Registration cancelled." : "Inscription annulée."
        : en ? "Registration saved." : "Inscription enregistrée.",
    );
  }

  function handleMeetingRsvp(meetingId: number, intention: "present" | "absent") {
    act("meeting", { meeting_id: meetingId, intention }, en ? "Answer saved." : "Réponse enregistrée.");
  }

  function handleApplyMission(missionId: number, cancel: boolean) {
    act(
      "mission",
      { mission_id: missionId, cancel },
      cancel
        ? en ? "Application withdrawn." : "Candidature retirée."
        : en ? "Application submitted." : "Candidature envoyée.",
    );
  }

  function handlePledge(e: React.FormEvent) {
    e.preventDefault();
    act(
      "pledge",
      { label: dueLabel, period: duePeriod, amount: dueAmount, due_date: dueDate },
      en ? "Promise sent to the treasurer." : "Promesse envoyée au trésorier.",
      () => {
        setDueLabel("");
        setDueAmount("");
        setDueDate("");
        setShowEngageDue(false);
      },
    );
  }

  function handleSubmitAid(e: React.FormEvent) {
    e.preventDefault();
    act(
      "aid",
      { kind_id: aidKind || account.aid_kinds[0]?.id, event_date: aidDate },
      en ? "Request submitted." : "Demande envoyée.",
      () => setShowAidForm(false),
    );
  }

  async function handleCreateTopic(e: React.FormEvent) {
    e.preventDefault();
    if (!topicTitle.trim()) return;
    setTopicSubmitting(true);
    setTopicError(null);
    try {
      const created = await createForumTopic(account.membership.id, topicTitle.trim(), topicBody.trim());
      if ("error" in created) {
        setTopicError(created.error || (en ? "Could not publish topic." : "Impossible de publier la discussion."));
        return;
      }
      setSelectedTopicId(created.id);
      setTopicTitle("");
      setTopicBody("");
      setShowNewTopic(false);
      router.refresh();
    } catch {
      setTopicError(en ? "The server cannot be reached. Try again." : "Le serveur est injoignable. Réessayez.");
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
                        onClick={() => {
                          setActive(item.id);
                          setActionFeedback(null);
                        }}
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
          {(manages || canAdmin) && (
            <div className="flex flex-col gap-1 border-t border-line pt-3">
              {manages && (
                <Link
                  href={`/association/${associationPortalSlug(account.association.name, account.association.id)}/manage`}
                  className="flex min-h-10 items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium text-foreground hover:bg-muted/10"
                >
                  <ClipboardList className="size-4 shrink-0" aria-hidden />
                  {en ? "Manage the association" : "Gérer l’association"}
                </Link>
              )}
              {canAdmin && (
                <Link
                  href="/apps/associations"
                  className="flex min-h-10 items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium text-foreground hover:bg-muted/10"
                >
                  <Settings2 className="size-4 shrink-0" aria-hidden />
                  {en ? "Administration" : "Administration"}
                </Link>
              )}
            </div>
          )}
        </nav>
      </aside>

      <div className="min-w-0 flex-1 flex flex-col gap-4">
        {actionFeedback && (
          <div
            role="status"
            className={`rounded-lg border px-4 py-2.5 text-sm font-medium ${
              actionFeedback.type === "success"
                ? "border-success/30 bg-success/10 text-success"
                : "border-danger/30 bg-danger/10 text-danger"
            }`}
          >
            {actionFeedback.text}
          </div>
        )}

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
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold">{en ? "My dues" : "Mes cotisations"}</h3>
              <button
                type="button"
                onClick={() => setShowEngageDue((v) => !v)}
                className="btn-primary text-xs"
              >
                {showEngageDue
                  ? en
                    ? "Cancel"
                    : "Annuler"
                  : en
                    ? "+ Promise dues"
                    : "+ Promettre une cotisation"}
              </button>
            </div>
            {showEngageDue && (
              <form onSubmit={handlePledge} className="mb-5 grid gap-3 rounded-lg border border-line p-4 sm:grid-cols-2">
                <label className="flex flex-col gap-1 text-sm">
                  {en ? "What for" : "Objet"}
                  <input
                    type="text"
                    required
                    maxLength={120}
                    value={dueLabel}
                    onChange={(e) => setDueLabel(e.target.value)}
                    placeholder={en ? "e.g. Dues Q1 2027" : "ex. : Cotisation 1er trimestre 2027"}
                    className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                  />
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  {en ? "Period" : "Période"}
                  <select
                    value={duePeriod}
                    onChange={(e) => setDuePeriod(e.target.value)}
                    className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                  >
                    <option value="monthly">{en ? "Monthly" : "Mensuelle"}</option>
                    <option value="quarterly">{en ? "Quarterly" : "Trimestrielle"}</option>
                    <option value="yearly">{en ? "Yearly" : "Annuelle"}</option>
                  </select>
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  {en ? "Amount" : "Montant"}
                  <input
                    type="number"
                    required
                    min="0.01"
                    step="0.01"
                    value={dueAmount}
                    onChange={(e) => setDueAmount(e.target.value)}
                    className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                  />
                </label>
                <label className="flex flex-col gap-1 text-sm">
                  {en ? "I will pay before" : "Je paierai avant le"}
                  <input
                    type="date"
                    required
                    value={dueDate}
                    onChange={(e) => setDueDate(e.target.value)}
                    className="w-full rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                  />
                </label>
                <p className="text-xs text-muted">
                  {en
                    ? "The treasurer checks your promise. It becomes a due only once accepted."
                    : "Le trésorier vérifie votre promesse. Elle devient une cotisation à payer seulement une fois acceptée."}
                </p>
                <button type="submit" disabled={acting} className="btn-primary justify-self-end">
                  {acting ? "..." : en ? "Send the promise" : "Envoyer la promesse"}
                </button>
              </form>
            )}
            {account.dues_pledges.length > 0 && (
              <div className="mb-5">
                <h4 className="text-sm font-semibold">{en ? "My promises" : "Mes promesses"}</h4>
                <ul className="divide-y divide-line">
                  {account.dues_pledges.map((pledge) => (
                    <li key={pledge.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium">{pledge.label}</span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                              pledge.status === "pending" ? "bg-warning/15 text-warning" : "bg-danger/15 text-danger"
                            }`}
                          >
                            {pledge.status === "pending"
                              ? en ? "Waiting for the treasurer" : "En attente du trésorier"
                              : en ? "Declined" : "Refusée"}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-muted">
                          {en ? "Before" : "Avant le"} {dateLabel(pledge.due_date, locale)}
                          {pledge.reason && ` · ${en ? "Reason:" : "Motif :"} ${pledge.reason}`}
                        </p>
                      </div>
                      <span className="font-semibold tabular-nums">{pledge.amount}</span>
                      {pledge.status === "pending" && (
                        <button
                          type="button"
                          disabled={acting}
                          onClick={() =>
                            act(
                              "pledge",
                              { pledge_id: pledge.id, cancel: true },
                              en ? "Promise withdrawn." : "Promesse retirée.",
                            )
                          }
                          className="btn-secondary text-xs"
                        >
                          {en ? "Withdraw" : "Retirer"}
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {account.dues.length ? (
              <div className="flex flex-col gap-4">
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-lg border border-line p-3">
                    <p className="text-xs text-muted">{en ? "Total billed" : "Total appelé"}</p>
                    <p className="mt-1 text-lg font-semibold tabular-nums">
                      {account.dues.reduce((sum, d) => sum + Number(d.amount || 0), 0).toFixed(2)}
                    </p>
                  </div>
                  <div className="rounded-lg border border-line p-3">
                    <p className="text-xs text-muted">{en ? "Total paid" : "Total payé"}</p>
                    <p className="mt-1 text-lg font-semibold tabular-nums text-success">
                      {account.dues.reduce((sum, d) => sum + Number(d.paid || 0), 0).toFixed(2)}
                    </p>
                  </div>
                  <div className="rounded-lg border border-line p-3">
                    <p className="text-xs text-muted">{en ? "Remaining balance" : "Reste à payer"}</p>
                    <p className="mt-1 text-lg font-semibold tabular-nums text-warning">
                      {account.dues.reduce((sum, d) => sum + Number(d.balance || 0), 0).toFixed(2)}
                    </p>
                  </div>
                </div>

                <ul className="divide-y divide-line">
                  {account.dues.map((due) => {
                    const balance = Number(due.balance || 0);
                    const isOverdue = balance > 0 && due.due_date && new Date(due.due_date) < new Date();
                    return (
                      <li key={due.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-medium">{due.label}</span>
                            {balance <= 0 ? (
                              <span className="rounded-full bg-success/15 px-2 py-0.5 text-xs font-medium text-success">
                                {en ? "Paid" : "Soldé"}
                              </span>
                            ) : isOverdue ? (
                              <span className="rounded-full bg-danger/15 px-2 py-0.5 text-xs font-medium text-danger">
                                {en ? "Overdue" : "En retard"}
                              </span>
                            ) : (
                              <span className="rounded-full bg-warning/15 px-2 py-0.5 text-xs font-medium text-warning">
                                {en ? "Due" : "À payer"}
                              </span>
                            )}
                          </div>
                          <p className="mt-1 text-xs text-muted">
                            {en ? "Due" : "Échéance"} {dateLabel(due.due_date, locale)} ·{" "}
                            {en ? "Amount" : "Montant"}: {due.amount} · {en ? "Paid" : "Payé"}: {due.paid}
                          </p>
                        </div>
                        <div className="text-end">
                          <span
                            className={`block font-semibold tabular-nums ${
                              balance > 0 ? (isOverdue ? "text-danger" : "text-warning") : "text-success"
                            }`}
                          >
                            {due.balance}
                          </span>
                          <span className="text-xs text-muted">{en ? "remaining" : "reste à payer"}</span>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </div>
            ) : (
              <p className="text-sm text-muted">{en ? "No unpaid dues." : "Aucune cotisation impayée."}</p>
            )}
          </section>
        )}

        {active === "card" && (
          <section className="card p-5 flex flex-col gap-6">
            <div>
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold">{en ? "My member card" : "Ma carte d’adhérent"}</h3>
                {account.cards.length > 0 && (
                  <button type="button" onClick={() => window.print()} className="btn-secondary text-xs">
                    {en ? "Download / Print card" : "Télécharger / Imprimer la carte"}
                  </button>
                )}
              </div>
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
            </div>

            <form onSubmit={handleSaveProfile} className="border-t border-line pt-5 flex flex-col gap-3">
              <h4 className="text-sm font-semibold">
                {en ? "Update my information" : "Mettre à jour mes informations"}
              </h4>
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="tel"
                  value={profilePhone}
                  onChange={(e) => setProfilePhone(e.target.value)}
                  placeholder={en ? "Phone" : "Téléphone"}
                  className="rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                />
                <input
                  type="email"
                  value={profileEmail}
                  onChange={(e) => setProfileEmail(e.target.value)}
                  placeholder={en ? "Email" : "E-mail"}
                  className="rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                />
                <input
                  type="text"
                  value={profileProfession}
                  onChange={(e) => setProfileProfession(e.target.value)}
                  placeholder={en ? "Profession" : "Profession"}
                  className="rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                />
              </div>
              <div className="flex items-center justify-end gap-3">
                <button type="submit" className="btn-primary text-xs">
                  {en ? "Save changes" : "Enregistrer"}
                </button>
              </div>
            </form>
          </section>
        )}

        {active === "activities" && (
          <section className="card p-5">
            <h3 className="text-base font-semibold">{en ? "Upcoming activities" : "Activités à venir"}</h3>
            <p className="mb-4 mt-1 text-xs text-muted">
              {en
                ? "Events, workshops, and community outings open to members."
                : "Événements, ateliers et sorties de la vie associative (inscription libre)."}
            </p>
            {account.activities.length ? (
              <ul className="divide-y divide-line">
                {account.activities.map((activity) => (
                  <li key={activity.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <div>
                      <p className="font-medium">{activity.title}</p>
                      <p className="mt-1 text-muted">
                        {dateLabel(activity.start, locale)}
                        {activity.place && ` · ${activity.place}`}
                        {activity.registrations > 0 &&
                          ` · ${activity.registrations} ${en ? "registered" : activity.registrations > 1 ? "inscrits" : "inscrit"}`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {activity.registered && (
                        <span className="rounded-full bg-success/15 px-2.5 py-1 text-xs font-medium text-success">
                          {en ? "Registered" : "Inscrit"}
                        </span>
                      )}
                      <button
                        type="button"
                        disabled={acting}
                        onClick={() => handleParticipateActivity(activity.id, activity.registered)}
                        className="btn-secondary text-xs"
                      >
                        {activity.registered
                          ? en ? "Cancel my registration" : "Annuler mon inscription"
                          : en ? "Register" : "M’inscrire"}
                      </button>
                    </div>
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
            <h3 className="text-base font-semibold">{en ? "Upcoming meetings" : "Réunions à venir"}</h3>
            <p className="mb-4 mt-1 text-xs text-muted">
              {en
                ? "Formal governance meetings (Board, General Assembly). Tell us whether you will attend; presence is recorded on the day."
                : "Instances officielles (AG, Bureau). Annoncez votre présence ; elle est constatée le jour même."}
            </p>
            {account.meetings.length ? (
              <ul className="divide-y divide-line">
                {account.meetings.map((meeting) => {
                  const rsvp = meeting.reply;
                  return (
                    <li key={meeting.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                      <div>
                        <p className="font-medium">{meeting.title}</p>
                        <p className="mt-1 text-muted">
                          {dateLabel(meeting.starts_at, locale)}
                          {meeting.place && ` · ${meeting.place}`}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          disabled={acting}
                          aria-pressed={rsvp === "present"}
                          onClick={() => handleMeetingRsvp(meeting.id, "present")}
                          className={`rounded-md border px-2.5 py-1 text-xs font-medium ${
                            rsvp === "present"
                              ? "border-success bg-success/15 text-success"
                              : "border-line hover:bg-muted/10"
                          }`}
                        >
                          {en ? "I will attend" : "Je serai présent"}
                        </button>
                        <button
                          type="button"
                          disabled={acting}
                          aria-pressed={rsvp === "absent"}
                          onClick={() => handleMeetingRsvp(meeting.id, "absent")}
                          className={`rounded-md border px-2.5 py-1 text-xs font-medium ${
                            rsvp === "absent"
                              ? "border-danger bg-danger/15 text-danger"
                              : "border-line hover:bg-muted/10"
                          }`}
                        >
                          {en ? "I will be absent" : "Je serai absent"}
                        </button>
                      </div>
                    </li>
                  );
                })}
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
              <div className="flex min-h-[calc(100vh-8rem)] flex-col md:flex-row">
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
                    <div className="flex flex-1 flex-col gap-4">
                      <div>
                        <div className="mb-4 flex items-center gap-2 border-b border-line pb-3">
                          <span className="text-lg font-bold text-muted">#</span>
                          <h3 className="text-base font-semibold">{selectedTopic.title}</h3>
                        </div>
                        <div className="flex flex-col gap-4">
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
                      <AssociationForumThread key={selectedTopic.id} topic={selectedTopic} locale={locale} />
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
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold">{en ? "Elections" : "Élections"}</h3>
              <div className="flex gap-1">
                {(
                  [
                    ["open", en ? "Open" : "Ouvertes"],
                    ["upcoming", en ? "Upcoming" : "À venir"],
                    ["closed", en ? "Closed" : "Terminées"],
                  ] as const
                ).map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setElectionFilter(key)}
                    className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                      electionFilter === key ? "bg-brand text-white" : "bg-muted/10 text-muted hover:text-foreground"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>
            {(() => {
              const filtered = account.elections.filter((e) => e.phase === electionFilter);
              return filtered.length ? (
                <ul className="divide-y divide-line">
                  {filtered.map((election) => (
                    <AssociationBallot
                      key={election.id}
                      ballot={election}
                      member={account.membership.id}
                      period={`${dateLabel(election.starts_at, locale)} – ${dateLabel(election.ends_at, locale)}`}
                      en={en}
                    />
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">
                  {en ? "No elections in this category." : "Aucun scrutin dans cette catégorie."}
                </p>
              );
            })()}
          </section>
        )}

        {active === "solidarity" && (
          <section className="card p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-semibold">{en ? "Solidarity & Support" : "Solidarité & Soutiens"}</h3>
              <button type="button" onClick={() => setShowAidForm((v) => !v)} className="btn-primary text-xs">
                {showAidForm ? (en ? "Cancel" : "Annuler") : en ? "+ New request" : "+ Nouvelle demande"}
              </button>
            </div>
            {showAidForm && (
              <form onSubmit={handleSubmitAid} className="mb-4 grid gap-3 rounded-lg border border-line p-4 sm:grid-cols-3">
                <select
                  value={aidKind}
                  onChange={(e) => setAidKind(e.target.value)}
                  className="rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                >
                  {account.aid_kinds.map((kind) => (
                    <option key={kind.id} value={kind.id}>
                      {kind.name}
                    </option>
                  ))}
                </select>
                <input
                  type="date"
                  required
                  value={aidDate}
                  onChange={(e) => setAidDate(e.target.value)}
                  className="rounded-lg border border-line bg-background px-3 py-2 text-sm focus:border-brand focus:outline-none"
                />
                <button type="submit" disabled={acting} className="btn-primary text-xs">
                  {acting ? "..." : en ? "Submit" : "Soumettre"}
                </button>
              </form>
            )}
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
                  <li key={mission.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <div>
                      <p className="font-medium">{mission.title}</p>
                      <p className="mt-1 text-muted">
                        {dateLabel(mission.starts_on, locale)}
                        {mission.place && ` · ${mission.place}`}
                        {mission.seats_left !== null &&
                          ` · ${mission.seats_left} / ${mission.seats} ${en ? "places left" : "places libres"}`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {mission.application && mission.application !== "withdrawn" && (
                        <span
                          className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                            mission.application === "accepted"
                              ? "bg-success/15 text-success"
                              : mission.application === "declined"
                                ? "bg-danger/15 text-danger"
                                : "bg-warning/15 text-warning"
                          }`}
                        >
                          {mission.application === "accepted"
                            ? en ? "Accepted" : "Acceptée"
                            : mission.application === "declined"
                              ? en ? "Declined" : "Refusée"
                              : en ? "Pending approval" : "En attente"}
                        </span>
                      )}
                      {mission.application === "pending" || mission.application === "accepted" ? (
                        <button
                          type="button"
                          disabled={acting}
                          onClick={() => handleApplyMission(mission.id, true)}
                          className="btn-secondary text-xs"
                        >
                          {en ? "Withdraw" : "Me retirer"}
                        </button>
                      ) : mission.application !== "declined" && mission.seats_left !== 0 ? (
                        <button
                          type="button"
                          disabled={acting}
                          onClick={() => handleApplyMission(mission.id, false)}
                          className="btn-secondary text-xs"
                        >
                          {en ? "Apply" : "Postuler"}
                        </button>
                      ) : null}
                    </div>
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
                  <li key={document.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
                    <div>
                      <span className="font-medium">{document.title}</span>
                      <span className="ms-2 text-muted">
                        {document.kind} · {document.version}
                      </span>
                    </div>
                    {document.url ? (
                      <DocumentViewerButton title={document.title} url={document.url} locale={locale} />
                    ) : (
                      <span className="text-xs text-muted">{en ? "No file attached" : "Aucun fichier joint"}</span>
                    )}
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
