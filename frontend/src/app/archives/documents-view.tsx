import Link from "next/link";
import {
  File,
  FileImage,
  FileSpreadsheet,
  FileText,
  FileVideo,
  FolderClosed,
  LayoutGrid,
  List,
  Lock,
  PanelRight,
  Presentation,
} from "lucide-react";

import { Badge } from "@/components/ui";
import type { DocumentRow } from "@/lib/api";
import { DOCUMENT_STATUS_TONE, formatDate } from "@/lib/labels";

import { Preview } from "./preview";

export type Display = "list" | "grid" | "split";
export const DISPLAYS: Display[] = ["grid", "list", "split"];

export function asDisplay(v: string | undefined): Display {
  return v === "grid" || v === "split" ? v : "list";
}

type Row = DocumentRow & { folder_title?: string | null; type_name?: string | null };

function mimeOf(d: Row): string {
  const v = [...(d.versions ?? [])].reverse().find((x) => x.available);
  return (v?.mime_type || "").toLowerCase();
}

function KindIcon({ mime, className }: { mime: string; className: string }) {
  if (mime.startsWith("image/")) return <FileImage className={className} aria-hidden />;
  if (mime.startsWith("video/")) return <FileVideo className={className} aria-hidden />;
  if (mime.includes("sheet") || mime.includes("excel") || mime === "text/csv")
    return <FileSpreadsheet className={className} aria-hidden />;
  if (mime.includes("presentation")) return <Presentation className={className} aria-hidden />;
  if (mime === "application/pdf" || mime.includes("word") || mime.startsWith("text/"))
    return <FileText className={className} aria-hidden />;
  return <File className={className} aria-hidden />;
}

/** Three ways to show documents: mosaic, list, list with the selected document previewed on the right. */
export function DisplaySwitch({ current, href }: { current: Display; href: (d: Display) => string }) {
  const items: [Display, string, React.ReactNode][] = [
    ["grid", "Mosaïque", <LayoutGrid key="g" className="size-4" aria-hidden />],
    ["list", "Liste", <List key="l" className="size-4" aria-hidden />],
    ["split", "Liste avec aperçu", <PanelRight key="s" className="size-4" aria-hidden />],
  ];
  return (
    <nav aria-label="Affichage" className="flex gap-0.5 rounded-lg border border-line bg-surface p-0.5">
      {items.map(([d, label, icon]) => (
        <Link
          key={d}
          href={href(d)}
          title={label}
          aria-label={label}
          aria-current={current === d ? "page" : undefined}
          className={`rounded-md p-1.5 ${current === d ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`}
        >
          {icon}
        </Link>
      ))}
    </nav>
  );
}

function Meta({ d, intl }: { d: Row; intl: string }) {
  return (
    <span className="flex flex-wrap gap-x-3 text-sm text-muted">
      {d.type_name && <span>{d.type_name}</span>}
      {d.folder_title ? (
        <span className="inline-flex items-center gap-1">
          <FolderClosed className="size-3.5" aria-hidden /> {d.folder_title}
        </span>
      ) : (
        <span>
          <span className="font-mono">{d.node_code}</span> {d.node_title}
        </span>
      )}
      {d.document_date && <span className="tabular-nums">{formatDate(d.document_date, intl)}</span>}
    </span>
  );
}

function Title({ d }: { d: Row }) {
  return (
    <>
      {d.confidential && <Lock className="me-1 inline size-3.5" aria-label="Confidentiel" />}
      {d.title}
    </>
  );
}

export function DocumentsView({
  rows,
  display,
  selected,
  selectHref,
  intl,
  statusLabel,
}: {
  rows: Row[];
  display: Display;
  selected?: Row | null;
  selectHref: (id: string) => string;
  intl: string;
  statusLabel: (s: string) => string;
}) {
  if (display === "grid")
    return (
      <ul className="grid grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-3">
        {rows.map((d) => {
          const mime = mimeOf(d);
          const v = [...(d.versions ?? [])].reverse().find((x) => x.available);
          const thumb = !d.masked && v && /^image\/(png|jpe?g|gif|webp)$/.test(mime);
          return (
            <li key={d.id}>
              <Link
                href={`/archives/${d.id}`}
                className="card flex h-full flex-col overflow-hidden hover:border-brand"
                title={d.title}
              >
                <span className="flex h-28 items-center justify-center bg-gray-50 dark:bg-gray-900">
                  {thumb ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={`/files/${d.id}?version=${v!.number}&inline=1`}
                      alt=""
                      className="h-full w-full object-cover"
                      loading="lazy"
                    />
                  ) : (
                    <KindIcon mime={mime} className="size-12 text-muted" />
                  )}
                </span>
                <span className="flex flex-1 flex-col gap-1 p-3">
                  <span className={`line-clamp-2 font-medium ${d.masked ? "text-muted italic" : ""}`}>
                    <Title d={d} />
                  </span>
                  <span className="mt-auto flex items-center justify-between gap-2 text-xs text-muted">
                    <span className="truncate">{d.type_name ?? d.node_title}</span>
                    <Badge tone={DOCUMENT_STATUS_TONE[d.status]}>{statusLabel(d.status)}</Badge>
                  </span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    );

  const list = (
    <ul className="card divide-y divide-line">
      {rows.map((d) => {
        const active = display === "split" && selected?.id === d.id;
        return (
          <li
            key={d.id}
            className={`flex items-start gap-3 px-4 py-3 ${active ? "bg-brand-subtle" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
          >
            <KindIcon mime={mimeOf(d)} className="mt-0.5 size-5 shrink-0 text-muted" />
            <div className="min-w-0 flex-1">
              <Link
                href={display === "split" ? selectHref(d.id) : `/archives/${d.id}`}
                scroll={display !== "split"}
                aria-current={active ? "true" : undefined}
                className={`font-medium hover:underline ${d.masked ? "text-muted italic" : "text-brand"}`}
              >
                <Title d={d} />
              </Link>
              <p className="mt-0.5">
                <Meta d={d} intl={intl} />
              </p>
            </div>
            <Badge tone={DOCUMENT_STATUS_TONE[d.status]}>{statusLabel(d.status)}</Badge>
          </li>
        );
      })}
    </ul>
  );
  if (display === "list") return list;
  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(320px,2fr)_3fr]">
      <div className="max-h-[80vh] overflow-y-auto">{list}</div>
      <div className="xl:sticky xl:top-4 xl:self-start">
        {selected ? (
          <>
            <div className="mb-2 flex items-center gap-2">
              <h2 className="min-w-0 flex-1 truncate font-semibold">{selected.title}</h2>
              <Link href={`/archives/${selected.id}`} className="btn-secondary h-8">
                Ouvrir la fiche
              </Link>
            </div>
            <Preview doc={selected} canDownload={selected.allowed_actions.includes("download")} />
          </>
        ) : (
          <div className="card flex min-h-[50vh] items-center justify-center p-6 text-sm text-muted">
            Choisissez un document dans la liste pour l&apos;afficher ici.
          </div>
        )}
      </div>
    </div>
  );
}
