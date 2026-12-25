import Link from "next/link";
import { notFound } from "next/navigation";
import { BookOpen, Download, Eye } from "lucide-react";

import { getT } from "@/i18n/server";
import { API_URL } from "@/lib/api";
import { currentReader, portalFetch, type UnitDetail } from "@/lib/portal";

import { UnitCard } from "../../unit-card";
import { RequestForm } from "../../space/forms";

const SECTIONS = [
  "scope_content",
  "admin_history",
  "archival_history",
  "arrangement",
  "accruals",
  "access_note",
  "reproduction_conditions",
  "language",
  "physical_characteristics",
  "finding_aids",
  "originals_location",
  "copies_location",
  "related_units",
  "publication_note",
  "note",
];

export default async function UnitPage({ params }: { params: Promise<{ entity: string; id: string }> }) {
  const { entity, id } = await params;
  const { t } = await getT();
  const [u, me] = await Promise.all([
    portalFetch<UnitDetail>(entity, `/units/${id}`).catch(() => null),
    currentReader(entity),
  ]);
  if (!u) notFound();
  const base = `/portal/${entity}`;
  // Add-on historical_archives_viewer: offered only when it answers for this unit.
  const viewer =
    u.files.length > 0 &&
    /^\d+$/.test(entity) &&
    (await fetch(`${API_URL}/historical_archives_viewer/public/${entity}/units/${u.id}`, { cache: "no-store" })
      .then((r) => r.ok)
      .catch(() => false));
  return (
    <div className="flex flex-col gap-6">
      <nav aria-label={t("portal.breadcrumb")} className="text-sm text-muted">
        <ol className="flex flex-wrap gap-1">
          {u.breadcrumb.map((b) => (
            <li key={b.id}>
              <Link href={`${base}/unit/${b.id}`} className="hover:underline">
                {b.reference_code} {b.title}
              </Link>{" "}
              ›
            </li>
          ))}
        </ol>
      </nav>
      <header>
        <h1 className="text-xl font-medium">{u.title}</h1>
        <p className="text-sm text-muted">
          {u.reference_code} · {u.level}
          {u.date_text ? ` · ${u.date_text}` : ""}
          {u.extent ? ` · ${u.extent}` : ""}
        </p>
      </header>
      {u.creator && (
        <section className="card p-4">
          <h2 className="font-medium">
            {t("portal.creator")} : {u.creator.name}
          </h2>
          {u.creator.dates && <p className="text-xs text-muted">{u.creator.dates}</p>}
          {u.creator.history && <p className="mt-1 whitespace-pre-line text-sm">{u.creator.history}</p>}
        </section>
      )}
      <dl className="card grid gap-3 p-4">
        {SECTIONS.filter((k) => u[k]).map((k) => (
          <div key={k}>
            <dt className="text-xs font-medium uppercase text-muted">{t(`portal.isad.${k}`)}</dt>
            <dd className="whitespace-pre-line text-sm">{u[k]}</dd>
          </div>
        ))}
        {u.terms.length > 0 && (
          <div>
            <dt className="text-xs font-medium uppercase text-muted">{t("portal.terms")}</dt>
            <dd className="flex flex-wrap gap-2 text-sm">
              {u.terms.map((term) => (
                <Link key={term.code} href={`${base}?term=${term.code}`} className="badge">
                  {term.name}
                </Link>
              ))}
            </dd>
          </div>
        )}
        {u.carriers.length > 0 && (
          <div>
            <dt className="text-xs font-medium uppercase text-muted">{t("portal.carriers")}</dt>
            <dd className="text-sm">{u.carriers.map((c) => `${c.quantity} × ${c.type}`).join(", ")}</dd>
          </div>
        )}
      </dl>
      {u.files.length > 0 && (
        <section>
          <h2 className="mb-2 font-medium">{t("portal.files")}</h2>
          {viewer && (
            <Link href={`${base}/viewer/${u.id}`} className="btn-primary mb-2 inline-flex items-center gap-1">
              <BookOpen className="size-4" aria-hidden /> Feuilleter les numérisations
            </Link>
          )}
          <ul className="flex flex-col gap-2">
            {u.files.map((f) => (
              <li key={f.id} className="card flex flex-wrap items-center gap-3 p-3 text-sm">
                <span className="me-auto">{f.filename}</span>
                <a href={`${base}/file/${f.id}`} target="_blank" rel="noreferrer" className="btn">
                  <Eye className="size-4" aria-hidden /> {t("portal.view")}
                </a>
                {u.allow_download && (
                  <a href={`${base}/file/${f.id}?download=1`} className="btn">
                    <Download className="size-4" aria-hidden /> {t("portal.download")}
                  </a>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
      {u.children.length > 0 && (
        <section>
          <h2 className="mb-2 font-medium">{t("portal.children")}</h2>
          <ul className="flex flex-col gap-3">
            {u.children.map((c) => (
              <UnitCard key={c.id} entity={entity} card={c} />
            ))}
          </ul>
        </section>
      )}
      <section className="card p-4">
        <h2 className="mb-2 font-medium">{t("portal.requestTitle")}</h2>
        {me?.status === "active" ? (
          <RequestForm entity={entity} unitId={u.id} />
        ) : (
          <p className="text-sm">
            {me ? t("portal.notActive") : t("portal.signInToRequest")}{" "}
            <Link href={`${base}/space`} className="text-brand underline">
              {t("portal.space")}
            </Link>
          </p>
        )}
      </section>
    </div>
  );
}
