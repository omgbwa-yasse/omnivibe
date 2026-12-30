"use client";

import { useState } from "react";
import { Download, Eye, FileText, X } from "lucide-react";

export function DocumentViewerButton({
  title,
  url,
  locale = "fr",
}: {
  title: string;
  url: string;
  locale?: string;
}) {
  const [open, setOpen] = useState(false);
  const en = locale === "en";

  return (
    <>
      <div className="inline-flex items-center gap-2">
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="inline-flex min-h-9 items-center gap-1.5 rounded-md px-2.5 py-1 text-sm font-medium text-brand hover:bg-brand/10"
        >
          <Eye className="size-4" aria-hidden />
          {en ? "Read" : "Lire"}
        </button>
        <a
          href={url}
          download
          className="inline-flex min-h-9 items-center gap-1.5 rounded-md px-2.5 py-1 text-sm font-medium text-muted hover:bg-muted/10 hover:text-foreground"
        >
          <Download className="size-4" aria-hidden />
          {en ? "Download" : "Télécharger"}
        </a>
      </div>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
          role="dialog"
          aria-modal="true"
          aria-label={title}
        >
          <div className="card flex h-[85vh] w-full max-w-5xl flex-col overflow-hidden bg-background">
            <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
              <div className="flex min-w-0 items-center gap-2">
                <FileText className="size-4 shrink-0 text-brand" aria-hidden />
                <h4 className="truncate text-sm font-semibold">{title}</h4>
              </div>
              <div className="flex items-center gap-2">
                <a href={url} download className="btn-secondary text-xs">
                  <Download className="size-3.5" aria-hidden />
                  {en ? "Download" : "Télécharger"}
                </a>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="rounded-md p-1.5 text-muted hover:bg-muted/10 hover:text-foreground"
                  aria-label={en ? "Close" : "Fermer"}
                >
                  <X className="size-4" aria-hidden />
                </button>
              </div>
            </header>
            <div className="flex-1 bg-muted/5">
              <iframe src={url} title={title} className="h-full w-full border-0" />
            </div>
          </div>
        </div>
      )}
    </>
  );
}
