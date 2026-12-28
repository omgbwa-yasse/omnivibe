"use client";

import { useEffect, useMemo, useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Search, Trash2 } from "lucide-react";

import { Field } from "@/components/form";
import { LINKS } from "@/components/nav-links";
import { SubmitForm } from "@/components/submit-form";
import { useT } from "@/i18n/client";
import { APPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";

import { createProfile, deleteProfile, saveProfileRights } from "../profile-actions";

export type Profile = {
  id: number;
  module: string;
  code: string;
  label: string;
  description: string;
  level: "admin" | "manager" | "reader" | "custom";
  permissions: string[];
  is_system: boolean;
  positions: number;
};
export type AppRights = {
  module: string;
  label: string;
  rights: { permission: string; description: string; object: string }[];
  profiles: Profile[];
};

function Tri({
  checked,
  mixed,
  label,
  disabled,
  onChange,
}: {
  checked: boolean;
  mixed?: boolean;
  label: string;
  disabled?: boolean;
  onChange: () => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (ref.current) ref.current.indeterminate = Boolean(mixed);
  }, [mixed]);
  return (
    <label className="flex min-h-8 min-w-8 cursor-pointer items-center justify-center rounded hover:bg-brand-subtle">
      <input
        ref={ref}
        type="checkbox"
        className="size-4 accent-[var(--color-brand)]"
        checked={checked}
        aria-label={label}
        title={label}
        disabled={disabled}
        onChange={onChange}
      />
    </label>
  );
}

/** Rights × profiles of each app, one foldable block per app (the matrix of Shelve, per application). */
export function ProfileMatrix({
  apps: raw,
  entityId,
  canManage,
  en,
}: {
  apps: AppRights[];
  entityId: number;
  canManage: boolean;
  en: boolean;
}) {
  const T = (fr: string, enText: string) => (en ? enText : fr);
  const { t } = useT();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [error, setError] = useState("");
  const [busy, start] = useTransition();
  // Local copy so a tick shows at once; the server answer refreshes it.
  const [local, setLocal] = useState<Record<number, string[]>>({});

  const nameOf = (a: AppRights) => {
    const cat = APPS.find((x) => x.module === a.module);
    if (cat) return en ? cat.en : cat.fr;
    const link = MODULE_HREF[a.module] && LINKS.find((l) => l.href === MODULE_HREF[a.module]);
    return link ? t(link.label) : a.label;
  };
  const apps = useMemo(
    () => raw.map((a) => ({ ...a, name: nameOf(a) })).sort((x, y) => x.name.localeCompare(y.name, en ? "en" : "fr")),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [raw, en],
  );
  const norm = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  const shown = apps.filter((a) => !q || norm(`${a.name} ${a.module}`).includes(norm(q)));

  const permsOf = (p: Profile) => local[p.id] ?? p.permissions;
  const save = (p: Profile, next: string[]) => {
    setLocal((l) => ({ ...l, [p.id]: next }));
    setError("");
    start(async () => {
      const r = await saveProfileRights(p.id, next);
      if (!r.ok) {
        setError(`${p.label} — ${r.message}`);
        setLocal((l) => Object.fromEntries(Object.entries(l).filter(([k]) => Number(k) !== p.id)));
      }
      router.refresh();
    });
  };
  const toggle = (p: Profile, perm: string) => {
    const have = permsOf(p);
    save(p, have.includes(perm) ? have.filter((x) => x !== perm) : [...have, perm]);
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-3">
        <label className="relative">
          <span className="sr-only">{T("Rechercher une application", "Search an app")}</span>
          <Search
            className="pointer-events-none absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted"
            aria-hidden
          />
          <input
            type="search"
            className="input h-9 w-72 ps-8"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder={T("Rechercher une application…", "Search an app…")}
          />
        </label>
        <span className="text-sm text-muted">
          {T(`${shown.length} application(s)`, `${shown.length} app(s)`)}
          {busy && ` · ${T("enregistrement…", "saving…")}`}
        </span>
      </div>
      {error && (
        <p role="alert" className="rounded-md border border-danger bg-danger-subtle px-3 py-2 text-sm text-danger-text">
          {error}
        </p>
      )}
      {shown.map((a) => {
        const all = a.rights.map((r) => r.permission);
        return (
          <details key={a.module} className="card p-0" open={shown.length === 1}>
            <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-4 py-3">
              <span className="font-semibold">{a.name}</span>
              <span className="text-xs text-muted">
                {T(
                  `${a.rights.length} droit(s) · ${a.profiles.length} profil(s)`,
                  `${a.rights.length} right(s) · ${a.profiles.length} profile(s)`,
                )}
              </span>
              <span className="ms-auto flex flex-wrap gap-1">
                {a.profiles.map((p) => (
                  <span key={p.id} className="rounded-full bg-canvas px-2 py-0.5 text-xs text-muted">
                    {p.label} · {permsOf(p).length}
                    {p.positions ? ` · ${T(`${p.positions} poste(s)`, `${p.positions} position(s)`)}` : ""}
                  </span>
                ))}
              </span>
            </summary>
            <div className="overflow-x-auto border-t border-line">
              <table data-keep className="w-full text-sm">
                <thead className="bg-canvas text-muted">
                  <tr>
                    <th className="px-3 py-2 text-start">{T("Droit", "Right")}</th>
                    {a.profiles.map((p) => (
                      <th key={p.id} className="px-2 py-2 text-center font-medium" title={p.description}>
                        {p.label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  <tr className="border-t border-line bg-brand-subtle/40">
                    <td className="px-3 py-1 font-medium">{T("Toute l'application", "The whole app")}</td>
                    {a.profiles.map((p) => {
                      const n = permsOf(p).filter((x) => all.includes(x)).length;
                      return (
                        <td key={p.id} className="px-2 py-1">
                          <Tri
                            checked={n === all.length && n > 0}
                            mixed={n > 0 && n < all.length}
                            label={`${p.label} — ${T("toute l'application", "whole app")}`}
                            disabled={!canManage || busy}
                            onChange={() => save(p, n === all.length ? [] : all)}
                          />
                        </td>
                      );
                    })}
                  </tr>
                  {a.rights.map((r) => (
                    <tr key={r.permission} className="border-t border-line">
                      <td className="px-3 py-1">
                        <span className="block">{r.description || r.permission}</span>
                        <code className="text-[11px] text-muted">{r.permission}</code>
                      </td>
                      {a.profiles.map((p) => (
                        <td key={p.id} className="px-2 py-1">
                          <Tri
                            checked={permsOf(p).includes(r.permission)}
                            label={`${p.label} — ${r.description || r.permission}`}
                            disabled={!canManage || busy}
                            onChange={() => toggle(p, r.permission)}
                          />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {canManage && (
              <div className="flex flex-wrap items-end gap-4 border-t border-line px-4 py-3">
                <SubmitForm action={createProfile} label={T("Créer le profil", "Create the profile")}>
                  <input type="hidden" name="entity_id" value={entityId} />
                  <input type="hidden" name="module" value={a.module} />
                  <Field
                    id={`new-${a.module}`}
                    name="label"
                    label={T("Nouveau profil (ex. Caissier)", "New profile (e.g. Cashier)")}
                    required
                  />
                </SubmitForm>
                {a.profiles
                  .filter((p) => !p.is_system)
                  .map((p) => (
                    <SubmitForm
                      key={p.id}
                      action={deleteProfile}
                      tone="secondary"
                      confirm={T(`Supprimer le profil « ${p.label} » ?`, `Delete the profile “${p.label}”?`)}
                      label={
                        <>
                          <Trash2 className="size-4" aria-hidden /> {p.label}
                        </>
                      }
                    >
                      <input type="hidden" name="id" value={p.id} />
                    </SubmitForm>
                  ))}
              </div>
            )}
          </details>
        );
      })}
    </div>
  );
}
