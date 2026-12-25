"use client";

import { useState } from "react";
import { X } from "lucide-react";

import { useT } from "@/i18n/client";

/**
 * List of short words (tags, keywords…) typed one by one: Enter or comma adds, × removes.
 * Posts a JSON list in the hidden input `name`, as the JSON fields expect.
 */
export function TagsInput({
  name,
  id,
  defaultValue,
  invalid,
  describedBy,
}: {
  name: string;
  id?: string;
  defaultValue?: string;
  invalid?: boolean;
  describedBy?: string;
}) {
  const { locale } = useT();
  const en = locale.startsWith("en");
  const [tags, setTags] = useState<string[]>(() => {
    try {
      const v = JSON.parse(defaultValue || "[]");
      return Array.isArray(v) ? v.map(String) : [];
    } catch {
      return [];
    }
  });
  const [draft, setDraft] = useState("");
  const add = (raw: string) => {
    const words = raw
      .split(",")
      .map((w) => w.trim())
      .filter(Boolean);
    if (words.length) setTags((t) => [...t, ...words.filter((w) => !t.includes(w))]);
    setDraft("");
  };
  return (
    <div
      className={`input flex h-auto min-h-9 flex-wrap items-center gap-1 py-1 ${invalid ? "border-danger" : ""}`}
      onClick={(e) => (e.currentTarget.querySelector("input:not([type=hidden])") as HTMLInputElement | null)?.focus()}
    >
      <input type="hidden" name={name} value={JSON.stringify(tags)} />
      {tags.map((t) => (
        <span
          key={t}
          className="inline-flex items-center gap-1 rounded-full bg-brand-subtle px-2 py-0.5 text-xs text-brand"
        >
          {t}
          <button
            type="button"
            aria-label={`${en ? "Remove" : "Retirer"} ${t}`}
            onClick={() => setTags((all) => all.filter((x) => x !== t))}
          >
            <X className="size-3" aria-hidden />
          </button>
        </span>
      ))}
      <input
        id={id}
        value={draft}
        aria-describedby={describedBy}
        onChange={(e) => (e.target.value.endsWith(",") ? add(e.target.value) : setDraft(e.target.value))}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            add(draft);
          } else if (e.key === "Backspace" && !draft && tags.length) setTags((t) => t.slice(0, -1));
        }}
        onBlur={() => draft && add(draft)}
        placeholder={tags.length ? "" : en ? "Type, then Enter" : "Saisir puis Entrée"}
        className="min-w-24 flex-1 border-0 bg-transparent p-0 text-sm outline-none focus:ring-0"
      />
    </div>
  );
}
