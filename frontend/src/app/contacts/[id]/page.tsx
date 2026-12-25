import Link from "next/link";
import { notFound } from "next/navigation";
import {
  Archive,
  ArrowDownLeft,
  ArrowUpRight,
  Building,
  Combine,
  Lock,
  Mail as MailIcon,
  MapPin,
  Pencil,
  Phone,
  Plus,
  User,
} from "lucide-react";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Contact,
  Mail,
  allRows,
  contactHistory,
  findRow,
  type ContactRow,
  type HistoryRow,
  type MailRow,
} from "@/lib/api";
import { MAIL_STATUS_TONE, formatDate, formatDateTime } from "@/lib/labels";

import { ContactActionPanel } from "./action-panel";

/** A08 — Contact record: details, people, mail exchanged, history, and the actions the API allows. */
export default async function ContactPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl, timeZone } = await getT();

  let contact: ContactRow | null;
  let mails: MailRow[] = [];
  let members: ContactRow[] = [];
  let mergeable: ContactRow[] = [];
  let history: HistoryRow[] = [];
  try {
    contact = await findRow<ContactRow>(Contact, id);
    if (contact) {
      const c = contact;
      [mails, members, mergeable, history] = await Promise.all([
        allRows<MailRow>(Mail.where("correspondent_id", "=", c.id).orderBy("date", "desc"), 50),
        c.kind === "company"
          ? allRows<ContactRow>(Contact.where("company_id", "=", c.id).orderBy("name", "asc"))
          : Promise.resolve([]),
        c.allowed_actions?.includes("merge")
          ? allRows<ContactRow>(
              Contact.where("entity", "=", c.entity_id).where("kind", "=", c.kind).orderBy("name", "asc"),
            )
          : Promise.resolve([]),
        contactHistory(c.id),
      ]);
      mergeable = mergeable.filter((m) => m.id !== c.id);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!contact) notFound();

  const Icon = contact.kind === "company" ? Building : User;
  const actions = contact.allowed_actions ?? [];

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("contacts.title"), href: "/contacts" }, { label: contact.name }]}
        actions={
          actions.includes("update") && (
            <Link href={`/contacts/${contact.id}/edit`} className="btn-secondary">
              <Pencil className="size-4" aria-hidden /> {t("contacts.edit.action")}
            </Link>
          )
        }
      />
      <div className="grid gap-4 p-4 lg:grid-cols-[320px_1fr]">
        <div className="flex flex-col gap-4">
          <aside className="card p-5">
            {contact.state === "merged" && (
              <p role="status" className="mb-4 rounded-md bg-gray-100 p-3 text-sm dark:bg-gray-800">
                <Combine className="me-1 inline size-4" aria-hidden />
                {t("contacts.mergedBanner", { name: contact.merged_into_name })}{" "}
                <Link href={`/contacts/${contact.merged_into_id}`} className="text-brand hover:underline">
                  {t("contacts.openKept")}
                </Link>
              </p>
            )}
            {contact.state === "archived" && (
              <p role="status" className="mb-4 rounded-md bg-gray-100 p-3 text-sm dark:bg-gray-800">
                <Archive className="me-1 inline size-4" aria-hidden /> {t("contacts.archivedBanner")}
              </p>
            )}
            <span className="mb-3 grid size-14 place-items-center rounded-full bg-brand-subtle text-brand">
              <Icon className="size-7" aria-label={t(`contacts.kind.${contact.kind}`)} />
            </span>
            <h1 className="text-xl font-medium">{contact.name}</h1>
            {(contact.job_title || contact.company_name) && (
              <p className="text-muted">
                {contact.job_title}
                {contact.job_title && contact.company_name && " · "}
                {contact.company_id && (
                  <Link href={`/contacts/${contact.company_id}`} className="text-brand hover:underline">
                    {contact.company_name}
                  </Link>
                )}
              </p>
            )}
            {contact.tags.length > 0 && (
              <ul className="mt-2 flex flex-wrap gap-1">
                {contact.tags.map((tag) => (
                  <li key={tag}>
                    <Link href={`/contacts?tag=${encodeURIComponent(tag)}`}>
                      <Badge tone="brand">{tag}</Badge>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            {contact.masked ? (
              <p className="mt-4 flex items-start gap-2 text-sm text-muted">
                <Lock className="mt-0.5 size-4 shrink-0" aria-hidden /> {t("contacts.masked")}
              </p>
            ) : (
              <ul className="mt-4 space-y-2 text-sm">
                {contact.email && (
                  <li className="flex items-center gap-2">
                    <MailIcon className="size-4 text-muted" aria-label={t("contacts.form.email")} />
                    <a href={`mailto:${contact.email}`} className="text-brand hover:underline">
                      {contact.email}
                    </a>
                  </li>
                )}
                {contact.phone && (
                  <li className="flex items-center gap-2">
                    <Phone className="size-4 text-muted" aria-label={t("contacts.form.phone")} />
                    <a href={`tel:${contact.phone}`} className="text-brand hover:underline">
                      {contact.phone}
                    </a>
                  </li>
                )}
                {(contact.address || contact.city) && (
                  <li className="flex items-start gap-2">
                    <MapPin className="mt-0.5 size-4 text-muted" aria-label={t("contacts.form.address")} />
                    <span>{[contact.address, contact.city, contact.country].filter(Boolean).join(", ")}</span>
                  </li>
                )}
              </ul>
            )}
            {!contact.masked && contact.notes && (
              <p className="mt-4 border-t border-line pt-3 text-sm whitespace-pre-line">{contact.notes}</p>
            )}
            {members.length > 0 && (
              <>
                <h2 className="mt-4 mb-2 border-t border-line pt-3 text-sm font-medium">{t("contacts.people")}</h2>
                <ul className="space-y-1 text-sm">
                  {members.map((m) => (
                    <li key={m.id}>
                      <Link href={`/contacts/${m.id}`} className="text-brand hover:underline">
                        {m.name}
                      </Link>
                      {m.job_title && <span className="text-muted"> · {m.job_title}</span>}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </aside>

          <aside className="card p-5">
            <h2 className="mb-3 font-medium">{t("contacts.actions.title")}</h2>
            <ContactActionPanel contact={contact} mergeable={mergeable} />
          </aside>
        </div>

        <div className="flex flex-col gap-4">
          <section className="card p-5" aria-labelledby="mail-history">
            <div className="mb-3 flex items-center">
              <h2 id="mail-history" className="me-auto text-lg font-medium">
                {t("contacts.mailHistory")}
              </h2>
              <span className="text-sm text-muted tabular-nums">{mails.length}</span>
            </div>
            {mails.length === 0 ? (
              <p className="py-8 text-center text-muted">{t("contacts.noMail")}</p>
            ) : (
              <ul className="divide-y divide-line">
                {mails.map((m) => (
                  <li key={m.id} className="flex flex-wrap items-center gap-3 py-2">
                    {m.direction === "in" ? (
                      <ArrowDownLeft className="size-4 text-muted" aria-label={t("mail.direction.in")} />
                    ) : (
                      <ArrowUpRight className="size-4 text-muted" aria-label={t("mail.direction.out")} />
                    )}
                    <Link href={`/mail/${m.id}`} className="font-mono text-sm font-medium text-brand hover:underline">
                      {m.number}
                    </Link>
                    <span className="text-sm text-muted tabular-nums">{formatDate(m.date, intl)}</span>
                    <span className={`min-w-0 flex-1 truncate ${m.masked ? "text-muted italic" : ""}`}>
                      {m.subject}
                    </span>
                    <Badge tone={MAIL_STATUS_TONE[m.status]}>{t(`mail.status.${m.status}`)}</Badge>
                  </li>
                ))}
              </ul>
            )}
            {contact.state === "active" && (
              <Link href={`/mail/new?correspondent=${contact.id}`} className="btn-secondary mt-4">
                <Plus className="size-4" aria-hidden /> {t("contacts.registerMail")}
              </Link>
            )}
          </section>

          <section className="card p-5" aria-labelledby="history">
            <h2 id="history" className="mb-3 text-lg font-medium">
              {t("contacts.history.title")}
            </h2>
            {history.length === 0 ? (
              <p className="text-muted">{t("contacts.history.empty")}</p>
            ) : (
              <ol className="relative ms-2 border-s border-line">
                {history.map((h, i) => (
                  <li key={i} className="ms-4 pb-4 last:pb-0">
                    <span
                      className="absolute -start-1.5 mt-1.5 size-3 rounded-full border-2 border-surface bg-brand"
                      aria-hidden
                    />
                    <p className="text-sm font-medium">
                      {t(`contacts.history.${h.action}`, { defaultValue: h.action })}
                      {Array.isArray(h.details.fields) && (
                        <span className="font-normal text-muted">
                          {" · "}
                          {t("contacts.history.fields", {
                            fields: (h.details.fields as string[]).map((f) => t(`contacts.fields.${f}`)).join(", "),
                          })}
                        </span>
                      )}
                      {typeof h.details.absorbed === "string" && (
                        <span className="font-normal text-muted"> · {h.details.absorbed}</span>
                      )}
                      {typeof h.details.into === "string" && (
                        <span className="font-normal text-muted"> → {h.details.into}</span>
                      )}
                    </p>
                    <p className="text-xs text-muted">
                      {formatDateTime(h.at, intl, timeZone)} ·{" "}
                      {t("mail.history.by", { name: h.actor ?? t("mail.history.system") })}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
