import { Download, FileX, Lock } from "lucide-react";

import type { DocumentRow } from "@/lib/api";

/** The latest readable version shown as it is: PDF, image, sound, video or plain text. */
export function Preview({ doc, canDownload }: { doc: DocumentRow; canDownload: boolean }) {
  const v = doc.versions.find((x) => x.available); // newest first
  const box = "card flex min-h-[50vh] items-center justify-center p-6 text-center text-sm text-muted";
  if (doc.masked || !canDownload)
    return (
      <div className={box}>
        <Lock className="me-2 size-4" aria-hidden /> Aperçu non autorisé.
      </div>
    );
  if (!v)
    return (
      <div className={box}>
        <FileX className="me-2 size-4" aria-hidden /> Aucun fichier disponible.
      </div>
    );
  const src = `/files/${doc.id}?version=${v.number}&inline=1`;
  const mt = (v.mime_type || "").toLowerCase();
  const title = `${doc.title} — ${v.filename}`;
  let body: React.ReactNode;
  if (mt === "application/pdf" || mt === "text/plain") {
    body = <iframe src={src} title={title} className="h-[80vh] w-full rounded-md border-0 bg-white" />;
  } else if (/^image\/(png|jpe?g|gif|webp|bmp)$/.test(mt)) {
    // eslint-disable-next-line @next/next/no-img-element
    body = <img src={src} alt={title} className="mx-auto max-h-[80vh] max-w-full object-contain" />;
  } else if (mt.startsWith("audio/")) {
    body = <audio src={src} controls className="w-full" aria-label={title} />;
  } else if (mt.startsWith("video/")) {
    body = <video src={src} controls className="max-h-[80vh] w-full" aria-label={title} />;
  } else {
    return (
      <div className={`${box} flex-col gap-3`}>
        <p>Aperçu indisponible pour ce format ({v.filename}).</p>
        <a href={`/files/${doc.id}?version=${v.number}`} className="btn-secondary h-8" data-no-viewer>
          <Download className="size-3.5" aria-hidden /> Télécharger
        </a>
      </div>
    );
  }
  return (
    <section className="card overflow-hidden p-2" aria-label="Aperçu du document">
      {body}
      <p className="px-2 pt-2 text-xs text-muted">
        Version {v.number} · {v.filename}
      </p>
    </section>
  );
}
