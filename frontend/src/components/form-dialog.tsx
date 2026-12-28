"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { X } from "lucide-react";

import { useT } from "@/i18n/client";

/** Pages whose purpose is the form itself (creation page, settings): their forms stay on the page. */
const FORM_PAGE = /\/(new|settings|config|security|rights|login|webhooks)(\/|$)|^\/settings/;

/** True when a form with fields should open in a dialog ( : list first, the form on demand). */
export function useDialogForm(hasFields: boolean): boolean {
  const pathname = usePathname();
  return hasFields && !FORM_PAGE.test(pathname);
}

/**
 * Button that opens its form in a modal dialog of fixed width; closes when the action succeeds.
 * `open` text is the trigger label (the form's own submit label by default).
 */
export function FormDialog({
  label,
  tone = "primary",
  done,
  autoOpen,
  children,
}: {
  label: React.ReactNode;
  tone?: "primary" | "secondary";
  done?: unknown;
  /** Open on arrival (side menu « New … » button, ?new=1). */
  autoOpen?: boolean;
  children: React.ReactNode;
}) {
  const { t } = useT();
  const ref = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  // A short label ("Add", "Save") loses its object once the dialog covers the page: the title also
  // names the section the button sits in ("Add — Providers").
  const [context, setContext] = useState("");
  const [own, setOwn] = useState("");
  useEffect(() => {
    const heading = trigger.current?.closest("section, article, aside")?.querySelector("h2, h3")?.textContent?.trim();
    const text = trigger.current?.textContent?.trim() ?? "";
    if (heading && heading !== text && text.length < 20) {
      setOwn(text);
      setContext(heading);
    }
  }, []);
  useEffect(() => {
    if (done) ref.current?.close();
  }, [done]);
  useEffect(() => {
    if (autoOpen && !ref.current?.open) ref.current?.showModal();
  }, [autoOpen]);
  return (
    <>
      <button
        ref={trigger}
        type="button"
        className={`btn-${tone}`}
        aria-label={context ? `${own} — ${context}` : undefined}
        onClick={() => ref.current?.showModal()}
      >
        {label}
      </button>
      <dialog
        ref={ref}
        className="m-auto w-[min(40rem,calc(100vw-2rem))] rounded-xl border border-line bg-surface p-0 text-start text-fg shadow-xl backdrop:bg-black/40"
        onClick={(e) => {
          if (e.target === ref.current) ref.current?.close();
        }}
      >
        <div className="flex items-center justify-between border-b border-line px-4 py-2">
          <span className="font-semibold">
            {label}
            {context && <span className="font-normal text-muted"> — {context}</span>}
          </span>
          <button
            type="button"
            className="btn-secondary border-0 px-2"
            aria-label={t("common.close", { defaultValue: "Fermer" })}
            onClick={() => ref.current?.close()}
          >
            <X className="size-4" aria-hidden />
          </button>
        </div>
        <div className="max-h-[70vh] overflow-y-auto p-4 [&_form>div]:flex-col [&_form>div]:items-stretch">
          {children}
        </div>
      </dialog>
    </>
  );
}
