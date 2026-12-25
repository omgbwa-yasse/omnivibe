import Link from "next/link";
import { Fragment } from "react";

import { hrefFor, REF } from "@/lib/ai-links";
import { APPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";

export type MentionSigns = { app: string; person: string };
const esc = (v: string) => v.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

/** « @garage » (an app) or « __login » (a person) typed in the assistant, with the entity's symbols. */
function mentionRegex(signs: MentionSigns): RegExp {
  const a = esc(signs.app);
  const p = esc(signs.person);
  return new RegExp(
    `((?<![\\w@#/!+&$~])${a}[a-z][a-z_]{1,40}\\b(?!\\/)|(?<![\\w@#/!+&$~])${p}[\\p{L}\\p{N}_.-]{2,150})`,
    "u",
  );
}

function Mention({ word, signs }: { word: string; signs: MentionSigns }) {
  const app = word.startsWith(signs.app) && !word.startsWith(signs.person) ? word.slice(signs.app.length) : null;
  const href = app ? (MODULE_HREF[app] ?? (APPS.some((a) => a.module === app) ? `/apps/${app}` : null)) : null;
  const cls = "mx-0.5 inline-flex items-center rounded-full bg-brand-subtle px-1.5 text-xs font-medium text-brand";
  return href ? (
    <Link href={href} className={`${cls} no-underline hover:bg-brand hover:text-white`}>
      {word}
    </Link>
  ) : (
    <span className={cls}>{word}</span>
  );
}

/** Plain text with `@module/resource/id` turned into links and `**bold**` kept. */
export function RichText({
  text,
  openLabel,
  signs = { app: "@", person: "__" },
}: {
  text: string;
  openLabel: string;
  signs?: MentionSigns;
}) {
  const MENTION = mentionRegex(signs);
  const out: React.ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(REF)) {
    const at = m.index ?? 0;
    out.push(text.slice(last, at));
    const href = hrefFor(m[1]);
    out.push(
      href ? (
        <Link
          key={at}
          href={href}
          title={m[1]}
          className="mx-0.5 inline-flex items-center rounded border border-brand/40 bg-brand-subtle px-1.5 text-xs font-medium text-brand no-underline hover:bg-brand hover:text-white"
        >
          {openLabel} ↗
        </Link>
      ) : (
        <code key={at}>{m[1]}</code>
      ),
    );
    last = at + m[0].length;
  }
  out.push(text.slice(last));
  return (
    <>
      {out.map((part, i) =>
        typeof part === "string" ? (
          <Fragment key={`t${i}`}>
            {part
              .split(MENTION)
              .map((piece, k) =>
                k % 2 === 1 ? (
                  <Mention key={`m${k}`} word={piece} signs={signs} />
                ) : (
                  piece
                    .split(/(\*\*[^*]+\*\*)/)
                    .map((s, j) =>
                      s.startsWith("**") && s.endsWith("**") ? <strong key={`${k}-${j}`}>{s.slice(2, -2)}</strong> : s,
                    )
                ),
              )}
          </Fragment>
        ) : (
          part
        ),
      )}
    </>
  );
}
