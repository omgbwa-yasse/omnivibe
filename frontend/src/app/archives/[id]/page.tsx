import Link from "next/link";
import { notFound } from "next/navigation";
import { Download, FileX, Lock, Mail as MailIcon } from "lucide-react";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, ControlPanel, StatusBar } from "@/components/ui";
import { getT } from "@/i18n/server";

import { Preview } from "../preview";
import {
  Document,
  documentHistory,
  filingPlan,
  findRow,
  type DocumentRow,
  type FilingNodeRow,
  type HistoryRow,
} from "@/lib/api";
import { formatDate, formatDateTime, formatSize } from "@/lib/labels";

import { DocumentActionPanel } from "./action-panel";
import { Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { request } from "@/lib/api";
import { describeDocument } from "../metadata-actions";
import { MetadataInputs, MetadataValues } from "../metadata-inputs";

/** A07 — Document record: notice, versions (download), origin, history, and the allowed actions. */
export default async function DocumentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl, timeZone } = await getT();
  let doc: DocumentRow | null;
  let history: HistoryRow[] = [];
  let nodes: FilingNodeRow[] = [];
  let producers: { id: number; name: string; code: string }[] = [];
  try {
    doc = await findRow<DocumentRow>(Document, id);
    if (doc) {
      const canEdit = doc.allowed_actions.includes("update");
      [history, nodes, producers] = await Promise.all([
        documentHistory(doc.id),
        canEdit ? filingPlan(doc.entity_id, true) : Promise.resolve([]),
        canEdit
          ? request<{ data: typeof producers }>("GET", `/archives/producers?entity=${doc.entity_id}`).then(
              (r) => r.data,
            )
          : Promise.resolve([]),
      ]);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!doc) notFound();
  const canDownload = doc.allowed_actions.includes("download");

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("archives.title"), href: "/archives" }, { label: doc.masked ? "…" : doc.title }]}
      >
        <AddonLink addon="evidential_archiving" href={`/archives/${doc.id}/attestation`} label="Attestation d'intégrité" />
      </ControlPanel>
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("archives.col.status")}
          current={doc.status}
          steps={(["active", "closed", doc.status === "kept" ? "kept" : "destroyed"] as const).map((v) => ({
            value: v,
            label: t(`archives.status.${v}`),
          }))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="flex min-w-0 flex-col gap-4">
          <Preview doc={doc} canDownload={canDownload} />
          <section className="card p-6" aria-labelledby="history">
            <h2 id="history" className="mb-3 text-lg font-medium">
              {t("archives.history.title")}
            </h2>
            {history.length === 0 ? (
              <p className="text-muted">{t("archives.history.empty")}</p>
            ) : (
              <ol className="relative ms-2 border-s border-line">
                {history.map((h, i) => (
                  <li key={i} className="ms-4 pb-4 last:pb-0">
                    <span
                      className="absolute -start-1.5 mt-1.5 size-3 rounded-full border-2 border-surface bg-brand"
                      aria-hidden
                    />
                    <p className="text-sm font-medium">
                      {t(`archives.history.${h.action}`, { defaultValue: h.action })}
                      {typeof h.details.version === "number" && (
                        <span className="font-normal text-muted"> · v{h.details.version}</span>
                      )}
                    </p>
                    <p className="text-xs text-muted">
                      {formatDateTime(h.at, intl, timeZone)} ·{" "}
                      {t("mail.history.by", { name: h.actor ?? t("mail.history.system") })}
                    </p>
                    {typeof h.details.reason === "string" && <p className="mt-0.5 text-sm">« {h.details.reason} »</p>}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
        <div className="flex flex-col gap-4">
          <article className="card p-4">
            <h1
              className={`mb-1 flex flex-wrap items-center gap-2 text-xl font-medium ${doc.masked ? "text-muted italic" : ""}`}
            >
              {doc.confidential && <Lock className="size-5" aria-label={t("archives.detail.confidential")} />}
              {doc.title}
            </h1>
            {doc.masked && <p className="mb-4 text-sm text-muted">{t("archives.detail.masked")}</p>}
            <dl className="mt-3 flex flex-col">
              <Row label={t("archives.detail.node")}>
                <span className="font-mono">{doc.node_code}</span> {doc.node_title}
              </Row>
              <Row label="Producteur">{doc.producer_name ?? "—"}</Row>
              <Row label={t("archives.detail.date")}>{formatDate(doc.document_date, intl)}</Row>
              <Row label={t("archives.plan.finalAction")}>
                {t(`archives.finalAction.${doc.final_action || "none"}`)}
              </Row>
              {doc.closed_at && (
                <Row label={t("archives.detail.closedAt")}>{formatDateTime(doc.closed_at, intl, timeZone)}</Row>
              )}
              {doc.disposal_due_on && (
                <Row label={t("archives.detail.due")}>{formatDate(doc.disposal_due_on, intl)}</Row>
              )}
              {doc.disposed_at && (
                <Row label={t("archives.detail.disposedAt")}>{formatDateTime(doc.disposed_at, intl, timeZone)}</Row>
              )}
              {doc.disposal_reason && <Row label={t("archives.detail.reason")}>{doc.disposal_reason}</Row>}
              {doc.source_type === "correspondence.mail" && (
                <Row label={t("archives.detail.origin")}>
                  <Link
                    href={`/mail/${doc.source_id}`}
                    className="inline-flex items-center gap-1 font-mono text-brand hover:underline"
                  >
                    <MailIcon className="size-4" aria-hidden /> {doc.source_label}
                  </Link>
                </Row>
              )}
              <Row label={t("archives.detail.createdBy")}>{doc.created_by_name ?? "—"}</Row>
            </dl>

            <h2 className="mt-5 mb-2 font-medium">{t("archives.detail.versions")}</h2>
            <ul className="divide-y divide-line rounded-md border border-line">
              {doc.versions.map((v) => (
                <li key={v.number} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
                  <span className="font-medium">{t("archives.detail.version", { number: v.number })}</span>
                  <span className="min-w-0 flex-1 truncate text-muted">
                    {v.filename || "…"} · {formatSize(v.size, intl)} · {formatDateTime(v.uploaded_at, intl, timeZone)}
                    {v.uploaded_by_name && ` · ${v.uploaded_by_name}`}
                  </span>
                  {v.available && canDownload ? (
                    <a href={`/files/${doc.id}?version=${v.number}`} className="btn-secondary h-8">
                      <Download className="size-3.5" aria-hidden /> {t("archives.detail.download")}
                    </a>
                  ) : !v.available ? (
                    <span className="inline-flex items-center gap-1 text-xs text-danger-text dark:text-red-300">
                      <FileX className="size-3.5" aria-hidden /> {t("archives.detail.fileDestroyed")}
                    </span>
                  ) : null}
                  <span
                    className="w-full font-mono text-[11px] break-all text-muted"
                    title={t("archives.detail.checksum")}
                  >
                    SHA-256 {v.sha256}
                  </span>
                </li>
              ))}
            </ul>
          </article>
          <aside className="h-fit space-y-4">
            <DescriptionCard doc={doc} />
            <div className="card p-4">
              <h2 className="mb-3 font-medium">{t("archives.actions.title")}</h2>
              <DocumentActionPanel doc={doc} nodes={nodes} producers={producers} />
            </div>
          </aside>
        </div>
      </div>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-line py-2">
      <dt className="w-32 shrink-0 text-sm text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

/** Type, folder and metadata of the document (module 14, metadata after Shelve). */
async function DescriptionCard({ doc }: { doc: DocumentRow }) {
  const [types, folders] = await Promise.all([
    request<{ data: { id: number; name: string; is_active: boolean }[] }>(
      "GET",
      `/archives/metadata/types?entity=${doc.entity_id}&kind=document`,
    )
      .then((r) => r.data.filter((x) => x.is_active))
      .catch(() => []),
    request<{ data: { id: string; title: string; reference: string; status: string }[] }>(
      "GET",
      `/archives/folders?entity=${doc.entity_id}`,
    )
      .then((r) => r.data.filter((x) => x.status === "open" || x.id === doc.folder_id))
      .catch(() => []),
  ]);
  const fields = doc.fields_info ?? [];
  return (
    <section className="card p-4">
      <div className="mb-2 flex items-center gap-2">
        <h2 className="font-medium">Description</h2>
        {doc.status === "active" && (
          <span className="ms-auto">
            <SubmitForm action={describeDocument} tone="secondary" label="Modifier">
              <input type="hidden" name="id" value={doc.id} />
              <Select
                name="type_id"
                label="Type de document"
                defaultValue={String(doc.type_id ?? "")}
                options={[{ value: "", label: "—" }, ...types.map((x) => ({ value: String(x.id), label: x.name }))]}
                hint="Changer de type : enregistrez, puis rouvrez pour remplir ses métadonnées."
              />
              <Select
                name="folder_id"
                label="Dossier"
                defaultValue={doc.folder_id ?? ""}
                options={[
                  { value: "", label: "Aucun dossier" },
                  ...folders.map((x) => ({ value: x.id, label: `${x.reference} ${x.title}` })),
                ]}
              />
              <MetadataInputs fields={fields} />
            </SubmitForm>
          </span>
        )}
      </div>
      <dl className="mb-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt className="text-muted">Type</dt>
        <dd>{doc.type_name ?? "—"}</dd>
        <dt className="text-muted">Dossier</dt>
        <dd>
          {doc.folder_id ? (
            <Link href={`/archives/folders/${doc.folder_id}`} className="text-brand hover:underline">
              {doc.folder_title}
            </Link>
          ) : (
            "—"
          )}
        </dd>
      </dl>
      {doc.type_id ? <MetadataValues fields={fields} /> : null}
    </section>
  );
}
