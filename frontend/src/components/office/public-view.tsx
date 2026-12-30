"use client";

import { Download } from "lucide-react";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";

import { useT } from "@/i18n/client";

import { FileView } from "./doc-screen";
import { codecOf, KIND } from "./kinds";
import { Live } from "./live";
import { dateText, fill, wordsOf } from "./text";
import type { Kind } from "./types";

const RichEditor = dynamic(() => import("./rich-editor").then((m) => m.RichEditor), { ssr: false });
const SheetEditor = dynamic(() => import("./sheet/sheet-editor").then((m) => m.SheetEditor), { ssr: false });
const SlidesEditor = dynamic(() => import("./slides/slides-editor").then((m) => m.SlidesEditor), { ssr: false });
const nothing = () => undefined;

export type PublicDoc = {
  name: string;
  kind: Kind;
  content: unknown;
  text: string;
  mime: string;
  size: number;
  owner: string;
  expires_at: string;
  can_download: boolean;
  original: boolean;
  exports: string[];
};

/** A document opened through a link, without an account: reading only, nothing is sent back. */
export function PublicView({ doc, token }: { doc: PublicDoc; token: string }) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [live, setLive] = useState<Live | null>(null);
  useEffect(() => {
    if (!doc.content) return;
    let l: Live | null = null;
    let off = false;
    void codecOf(doc.kind).then((codec) => {
      if (!codec || off) return;
      l = new Live(0, 1, false, codec, nothing);
      codec.build(l.doc, doc.content);
      setLive(l);
    });
    return () => {
      off = true;
      l?.doc.destroy();
    };
  }, [doc]);
  const { icon: Icon, color } = KIND[doc.kind] ?? KIND.file;
  const file = `/office/s/${token}/file`;
  return (
    <div className="flex h-dvh flex-col">
      <header className="flex flex-wrap items-center gap-2 border-b border-line bg-surface px-4 py-2">
        <Icon className={`size-5 ${color}`} aria-hidden />
        <h1 className="min-w-0 truncate font-semibold">{doc.name}</h1>
        <p className="me-auto text-sm text-muted">
          {doc.owner}. {w.readOnly}. {fill(w.linkUntil, { n: dateText(doc.expires_at, locale) })}
        </p>
        {[...doc.exports, ...(doc.original && doc.can_download ? ["original"] : [])].map((ext) => (
          <a key={ext} href={`${file}/${ext}`} className="btn-secondary">
            <Download className="size-4" aria-hidden />
            {ext === "original" ? w.original : `.${ext}`}
          </a>
        ))}
      </header>
      <div className="flex min-h-0 flex-1">
        {doc.content ? (
          live && doc.kind === "sheet" ? (
            <SheetEditor live={live} canEdit={false} comments={[]} onHandle={nothing} onOpenComment={nothing} />
          ) : live && doc.kind === "slides" ? (
            <SlidesEditor
              docId={0}
              live={live}
              canEdit={false}
              comments={[]}
              onHandle={nothing}
              onOpenComment={nothing}
              onError={nothing}
            />
          ) : live ? (
            <RichEditor
              docId={0}
              entity={0}
              live={live}
              canEdit={false}
              paged={doc.kind === "word"}
              comments={[]}
              onHandle={nothing}
              onOpenComment={nothing}
              onError={nothing}
            />
          ) : (
            <p className="m-auto text-muted">{w.loading}</p>
          )
        ) : (
          <FileView info={{ ...doc, id: 0 }} base={`${file}/preview`} />
        )}
      </div>
    </div>
  );
}
