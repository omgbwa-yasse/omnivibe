"use client";

import { useState, useTransition } from "react";

import { saveIconStyle } from "@/app/settings/icon-style-actions";
import { AppLogo } from "@/components/app-logo";
import { ICON_STYLES, ICON_STYLE_LABELS, useIconStyle, type IconStyle } from "@/lib/icon-style";

const SAMPLE = ["accounting", "crm", "hr", "stock"];

/** Settings card: a super administrator picks the style of the application icons for every user. */
export function IconStylePicker({ lang, canEdit }: { lang: string; canEdit: boolean }) {
  const current = useIconStyle();
  const [pending, start] = useTransition();
  const [error, setError] = useState(false);
  const pick = (s: IconStyle) =>
    start(async () => {
      setError(!(await saveIconStyle(s)).ok);
    });
  return (
    <>
      <div role="radiogroup" aria-disabled={!canEdit} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {ICON_STYLES.map((s) => (
          <button
            key={s}
            type="button"
            role="radio"
            aria-checked={current === s}
            disabled={!canEdit || pending}
            onClick={() => pick(s)}
            className={`card flex flex-col items-center gap-3 p-4 ${canEdit ? "hover:border-brand" : "cursor-default"} ${
              current === s ? "border-brand ring-2 ring-brand/40" : canEdit ? "" : "opacity-60"
            }`}
          >
            <span className="flex gap-2">
              {SAMPLE.map((n) => (
                <AppLogo key={n} name={n} style={s} className="size-10" />
              ))}
            </span>
            <span className="font-medium">{lang === "en" ? ICON_STYLE_LABELS[s].en : ICON_STYLE_LABELS[s].fr}</span>
          </button>
        ))}
      </div>
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-600">
          {lang === "en" ? "The style could not be saved." : "Le style n'a pas pu être enregistré."}
        </p>
      )}
    </>
  );
}
