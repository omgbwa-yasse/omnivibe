"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Check, ChevronDown, ChevronLeft, ChevronRight, Search, X } from "lucide-react";

import { pickerPage } from "@/app/apps/picker-actions";
import { useT } from "@/i18n/client";

type Opt = { value: string | number; label: string };

/** Data read from the API page by page (records that pile up over time): search and A–Z run on the server. */
export type PickerSource = { endpoint: string; labelField: string; entity?: number; extra?: Record<string, string> };

const PAGE = 12;
const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
const fold = (s: string) =>
  s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

/**
 * Universal record picker: a field that opens a fixed-size dialog with a search bar on top, an A–Z filter,
 * a list of 12 rows and pagination. The chosen value is posted in a hidden input named `name`.
 * With `source` the rows come from the API (no limit on the list size); `options` then only seed the labels.
 */
export function Picker({
  name,
  id,
  options,
  defaultValue,
  placeholder,
  label,
  className,
  describedBy,
  invalid,
  source,
  defaultLabel,
  multiple,
  defaultLabels,
  value: controlled,
  onChange,
}: {
  name?: string;
  id?: string;
  options: Opt[];
  defaultValue?: string | number | readonly string[];
  placeholder?: string;
  label?: React.ReactNode;
  className?: string;
  describedBy?: string;
  invalid?: boolean;
  source?: PickerSource;
  /** Label of the current value when it is not among `options` (edit form). */
  defaultLabel?: string;
  /** Several values: one hidden input per value, the dialog stays open until « Valider ». */
  multiple?: boolean;
  /** Labels of the current values (multiple) that may be missing from `options`. */
  defaultLabels?: Record<string, string>;
  /** Controlled single value (with `onChange`), e.g. the till. */
  value?: string;
  onChange?: (value: string) => void;
}) {
  const { locale } = useT();
  const en = locale.startsWith("en");
  const ref = useRef<HTMLDialogElement>(null);
  const [own, setOwn] = useState(
    defaultValue == null || Array.isArray(defaultValue) ? "" : String(defaultValue as string | number),
  );
  const value = controlled ?? own;
  const setValue = (v: string) => {
    if (controlled === undefined) setOwn(v);
    onChange?.(v);
  };
  const [many, setMany] = useState<string[]>(() =>
    Array.isArray(defaultValue) ? (defaultValue as readonly string[]).map(String) : [],
  );
  const [q, setQ] = useState("");
  const [letter, setLetter] = useState("");
  const [page, setPage] = useState(0);
  const filtered = useMemo(() => {
    const fq = fold(q.trim());
    return options.filter((o) => {
      const l = fold(o.label);
      return (!fq || l.includes(fq)) && (!letter || l.startsWith(letter.toLowerCase()));
    });
  }, [options, q, letter]);
  const [remote, setRemote] = useState<{ rows: Opt[]; total: number; loading: boolean }>({
    rows: [],
    total: 0,
    loading: false,
  });
  const [opened, setOpened] = useState(false);
  const [labels, setLabels] = useState<Record<string, string>>(() => ({
    ...defaultLabels,
    ...(defaultLabel && defaultValue != null ? { [String(defaultValue)]: defaultLabel } : {}),
  }));
  const srcKey = source ? `${source.endpoint}|${source.labelField}|${source.entity ?? ""}` : "";
  useEffect(() => {
    if (!source || !opened) return;
    let live = true;
    const t = setTimeout(
      () => {
        setRemote((r) => ({ ...r, loading: true }));
        pickerPage(
          source.endpoint,
          source.labelField,
          source.entity,
          q.trim(),
          letter,
          page * PAGE,
          PAGE,
          source.extra,
        ).then((res) => {
          if (live) setRemote({ rows: res.rows, total: res.total, loading: false });
        });
      },
      q ? 250 : 0,
    );
    return () => {
      live = false;
      clearTimeout(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `source` is read through its stable key
  }, [srcKey, opened, q, letter, page]);
  const chosenLabel =
    options.find((o) => String(o.value) === value)?.label ?? labels[value] ?? (value ? `#${value}` : undefined);
  const labelOf = (v: string) => options.find((o) => String(o.value) === v)?.label ?? labels[v] ?? `#${v}`;
  const chosen = multiple
    ? many.length
      ? {
          label: many.length <= 2 ? many.map(labelOf).join(", ") : `${many.length} ${en ? "selected" : "sélectionnés"}`,
        }
      : undefined
    : value
      ? { label: chosenLabel }
      : undefined;
  const count = source ? remote.total : filtered.length;
  const pages = Math.max(1, Math.ceil(count / PAGE));
  const current = source ? page : Math.min(page, pages - 1);
  const rows = source ? remote.rows : filtered.slice(current * PAGE, current * PAGE + PAGE);
  const open = () => {
    setQ("");
    setLetter("");
    setPage(0);
    setOpened(true);
    ref.current?.showModal();
  };
  const pick = (v: string, label?: string) => {
    if (label) setLabels((m) => ({ ...m, [v]: label }));
    if (multiple) {
      setMany((all) => (all.includes(v) ? all.filter((x) => x !== v) : [...all, v]));
      return;
    }
    setValue(v);
    ref.current?.close();
  };
  return (
    <>
      {multiple ? (
        many.map((v) => <input key={v} type="hidden" name={name} value={v} />)
      ) : (
        <input type="hidden" name={name} value={value} />
      )}
      <button
        type="button"
        id={id}
        onClick={open}
        aria-haspopup="dialog"
        aria-describedby={describedBy}
        className={`input flex items-center justify-between gap-2 text-start ${invalid ? "border-danger" : ""} ${className ?? ""}`}
      >
        <span className={`truncate ${chosen ? "" : "text-muted"}`}>{chosen?.label ?? placeholder ?? "—"}</span>
        <ChevronDown className="size-4 shrink-0 text-muted" aria-hidden />
      </button>
      <dialog
        ref={ref}
        aria-label={typeof label === "string" ? label : undefined}
        className="m-auto flex h-[34rem] w-[min(40rem,calc(100vw-2rem))] flex-col rounded-xl border border-line bg-surface p-0 text-fg shadow-xl backdrop:bg-black/40 [&:not([open])]:hidden"
        onClick={(e) => {
          if (e.target === ref.current) ref.current?.close();
        }}
        onClose={() => setOpened(false)}
      >
        <div className="flex items-center gap-2 border-b border-line p-3">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted"
              aria-hidden
            />
            <input
              type="search"
              autoFocus
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(0);
              }}
              placeholder={en ? "Search…" : "Rechercher…"}
              className="input w-full ps-8"
            />
          </div>
          <button
            type="button"
            className="btn-secondary border-0 px-2"
            aria-label={en ? "Close" : "Fermer"}
            onClick={() => ref.current?.close()}
          >
            <X className="size-4" aria-hidden />
          </button>
        </div>
        <div className="flex flex-wrap gap-0.5 border-b border-line px-3 py-2 text-xs" role="group" aria-label="A–Z">
          {["", ...LETTERS].map((l) => (
            <button
              key={l || "all"}
              type="button"
              aria-pressed={letter === l}
              onClick={() => {
                setLetter(l);
                setPage(0);
              }}
              className={`min-w-6 rounded px-1 py-0.5 font-medium ${letter === l ? "bg-brand text-white" : "text-muted hover:bg-gray-100 dark:hover:bg-gray-800"}`}
            >
              {l || (en ? "All" : "Tous")}
            </button>
          ))}
        </div>
        <ul className="min-h-0 flex-1 overflow-y-auto p-1">
          {!multiple && placeholder !== undefined && current === 0 && !q && !letter && (
            <li>
              <button
                type="button"
                onClick={() => pick("")}
                className="w-full rounded-md px-3 py-2 text-start text-sm text-muted hover:bg-gray-100 dark:hover:bg-gray-800"
              >
                {placeholder || "—"}
              </button>
            </li>
          )}
          {rows.map((o) => {
            const on = multiple ? many.includes(String(o.value)) : String(o.value) === value;
            return (
              <li key={o.value}>
                <button
                  type="button"
                  onClick={() => pick(String(o.value), o.label)}
                  aria-current={(!multiple && on) || undefined}
                  aria-pressed={multiple ? on : undefined}
                  className={`flex w-full items-center gap-2 truncate rounded-md px-3 py-2 text-start text-sm hover:bg-gray-100 dark:hover:bg-gray-800 ${on ? "bg-brand-subtle font-medium text-brand" : ""}`}
                >
                  {multiple && (
                    <span
                      aria-hidden
                      className={`flex size-4 shrink-0 items-center justify-center rounded border ${on ? "border-brand bg-brand text-white" : "border-line"}`}
                    >
                      {on && <Check className="size-3" />}
                    </span>
                  )}
                  <span className="truncate">{o.label}</span>
                </button>
              </li>
            );
          })}
          {!rows.length && !(source && remote.loading) && (
            <li className="px-3 py-6 text-center text-sm text-muted">{en ? "No result." : "Aucun résultat."}</li>
          )}
        </ul>
        <div className="flex items-center justify-between border-t border-line px-3 py-2 text-sm text-muted">
          <span>
            {source && remote.loading ? "…" : count} {en ? "items" : "éléments"}
          </span>
          <span className="flex items-center gap-1">
            {multiple && (
              <button type="button" className="btn-primary me-2 px-3" onClick={() => ref.current?.close()}>
                {en ? "Done" : "Valider"} ({many.length})
              </button>
            )}
            <button
              type="button"
              className="btn-secondary px-2"
              disabled={current === 0}
              onClick={() => setPage(current - 1)}
              aria-label={en ? "Previous page" : "Page précédente"}
            >
              <ChevronLeft className="size-4" aria-hidden />
            </button>
            <span className="tabular-nums">
              {current + 1} / {pages}
            </span>
            <button
              type="button"
              className="btn-secondary px-2"
              disabled={current >= pages - 1}
              onClick={() => setPage(current + 1)}
              aria-label={en ? "Next page" : "Page suivante"}
            >
              <ChevronRight className="size-4" aria-hidden />
            </button>
          </span>
        </div>
      </dialog>
    </>
  );
}
