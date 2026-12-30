"use client";

import { Building2, Copy, Link2, Users } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { useT } from "@/i18n/client";

import { call, OfficeError } from "./api";
import { Dialog } from "./dialog";
import { colorOf } from "./live";
import { dateText, fill, wordsOf } from "./text";
import type { Level, Person } from "./types";

type ShareRow = {
  id: number;
  user: Person | null;
  unit: { id: number; name: string } | null;
  everyone: boolean;
  level: Exclude<Level, "owner">;
  until: string | null;
  inherited: boolean;
  from?: string;
};
type LinkRow = { id: number; level: Level; expires_at: string; can_download: boolean; uses: number };
type Sharing = { owner: Person; shares: ShareRow[]; links: LinkRow[]; can_manage: boolean };
type Found = { people: Person[]; units: { id: number; name: string }[] };

export function Avatar({ person, small }: { person: { id: number; name: string }; small?: boolean }) {
  const initials = person.name
    .split(/\s+/)
    .map((x) => x[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  return (
    <span
      title={person.name}
      style={{ background: colorOf(person.id) }}
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-semibold text-white ${small ? "size-6 text-[10px]" : "size-8 text-xs"}`}
    >
      <span aria-hidden>{initials}</span>
      <span className="sr-only">{person.name}</span>
    </span>
  );
}

export function ShareDialog({
  target,
  id,
  entity,
  name,
  links,
  maxDays,
  onClose,
}: {
  target: "doc" | "folder";
  id: number;
  entity: number;
  name: string;
  /** Links are allowed by the entity (documents only). */
  links: boolean;
  maxDays: number;
  onClose: () => void;
}) {
  const { locale } = useT();
  const w = wordsOf(locale);
  const [data, setData] = useState<Sharing | null>(null);
  const [q, setQ] = useState("");
  const [found, setFound] = useState<Found | null>(null);
  const [level, setLevel] = useState<ShareRow["level"]>("edit");
  const [until, setUntil] = useState("");
  const [error, setError] = useState("");
  const [days, setDays] = useState(Math.min(7, maxDays));
  const [linkLevel, setLinkLevel] = useState<ShareRow["level"]>("view");
  const [download, setDownload] = useState(true);
  const [fresh, setFresh] = useState("");
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => setData(await call<Sharing>("GET", `${target}/${id}/shares`)), [target, id]);
  const act = useCallback(
    async (fn: () => Promise<unknown>) => {
      setError("");
      try {
        await fn();
        await load();
      } catch (e) {
        setError((e instanceof OfficeError && e.message) || w.error);
      }
    },
    [load, w.error],
  );
  useEffect(() => {
    let live = true;
    call<Sharing>("GET", `${target}/${id}/shares`)
      .then((d) => live && setData(d))
      .catch((e: Error) => live && setError(e.message || w.error));
    return () => {
      live = false;
    };
  }, [target, id, w.error]);
  useEffect(() => {
    const timer = setTimeout(() => {
      call<Found>("GET", `people?entity=${entity}&q=${encodeURIComponent(q)}`)
        .then(setFound)
        .catch(() => setFound(null));
    }, 200);
    return () => clearTimeout(timer);
  }, [q, entity]);

  const add = (who: Record<string, unknown>) =>
    act(async () => {
      await call("POST", `${target}/${id}/shares`, { ...who, level, until: until || null });
      setQ("");
    });
  const levels = (["view", "comment", "edit"] as const).map((l) => (
    <option key={l} value={l}>
      {w[l]}
    </option>
  ));
  const taken = new Set(data?.shares.filter((s) => !s.inherited).map((s) => s.user?.id));
  const address = fresh && `${window.location.origin}${fresh}`;

  return (
    <Dialog title={fill(w.shareTitle, { n: name })} closeLabel={w.close} onClose={onClose}>
      {error && (
        <p role="alert" className="mb-3 rounded-md bg-danger-subtle px-3 py-2 text-sm text-danger-text">
          {error}
        </p>
      )}
      {data?.can_manage && (
        <div className="grid gap-2">
          <div className="flex flex-wrap gap-2">
            <input
              className="input min-w-44 flex-1"
              placeholder={w.sharePeople}
              aria-label={w.sharePeople}
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
            <select
              className="input w-auto"
              aria-label={w.share}
              value={level}
              onChange={(e) => setLevel(e.target.value as ShareRow["level"])}
            >
              {levels}
            </select>
            <label className="flex items-center gap-2 text-sm">
              {w.until}
              <input
                type="date"
                className="input w-auto"
                title={w.noLimit}
                value={until}
                onChange={(e) => setUntil(e.target.value)}
              />
            </label>
          </div>
          <ul className="max-h-48 overflow-y-auto rounded-md border border-line">
            {found?.people
              .filter((p) => p.id !== data.owner.id && !taken.has(p.id))
              .map((p) => (
                <Row key={`p${p.id}`} onClick={() => void add({ user_id: p.id })}>
                  <Avatar person={p} small />
                  <span className="truncate">{p.name}</span>
                  <span className="truncate text-xs text-muted">@{p.username}</span>
                </Row>
              ))}
            {found?.units.map((u) => (
              <Row key={`u${u.id}`} onClick={() => void add({ unit_id: u.id })}>
                <Users className="size-4 text-muted" aria-hidden />
                <span className="truncate">{u.name}</span>
                <span className="text-xs text-muted">{w.unit}</span>
              </Row>
            ))}
            {!q && (
              <Row onClick={() => void add({ everyone: true })}>
                <Building2 className="size-4 text-muted" aria-hidden />
                {w.everyone}
              </Row>
            )}
          </ul>
        </div>
      )}
      <ul className="mt-4 grid gap-2">
        {data && (
          <li className="flex items-center gap-2 text-sm">
            <Avatar person={data.owner} small />
            <span className="me-auto truncate">{data.owner.name}</span>
            <span className="text-muted">{w.owner}</span>
          </li>
        )}
        {data?.shares.map((s) => (
          <li key={`${s.id}${s.inherited}`} className="flex flex-wrap items-center gap-2 text-sm">
            {s.user ? <Avatar person={s.user} small /> : <Users className="size-6 p-1 text-muted" aria-hidden />}
            <span className="me-auto min-w-0 truncate">
              {s.user?.name ?? s.unit?.name ?? w.everyone}
              {(s.until || s.inherited) && (
                <span className="block text-xs text-muted">
                  {s.inherited
                    ? fill(w.inherited, { n: s.from ?? "" })
                    : `${w.until} ${new Date(`${s.until}T00:00`).toLocaleDateString(locale)}`}
                </span>
              )}
            </span>
            {s.inherited || !data.can_manage ? (
              <span className="text-muted">{w[s.level]}</span>
            ) : (
              <>
                <select
                  className="input w-auto"
                  aria-label={`${w.share} ${s.user?.name ?? s.unit?.name ?? w.everyone}`}
                  value={s.level}
                  onChange={(e) =>
                    void act(() =>
                      call("POST", `${target}/${id}/shares`, {
                        user_id: s.user?.id,
                        unit_id: s.unit?.id,
                        everyone: s.everyone,
                        level: e.target.value,
                        until: s.until,
                      }),
                    )
                  }
                >
                  {levels}
                </select>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => void act(() => call("DELETE", `share/${s.id}`))}
                >
                  {w.remove}
                </button>
              </>
            )}
          </li>
        ))}
      </ul>
      {links && data?.can_manage && (
        <section className="mt-5 border-t border-line pt-4">
          <h3 className="flex items-center gap-2 text-sm font-semibold">
            <Link2 className="size-4" aria-hidden />
            {w.links}
          </h3>
          <p className="mt-1 text-sm text-muted">{w.linkHint}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
            <select
              className="input w-auto"
              aria-label={w.links}
              value={linkLevel}
              onChange={(e) => setLinkLevel(e.target.value as ShareRow["level"])}
            >
              {levels}
            </select>
            <input
              type="number"
              min={1}
              max={maxDays}
              className="input w-20"
              aria-label={w.days}
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
            />
            {w.days}
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={download} onChange={(e) => setDownload(e.target.checked)} />
              {w.allowDownload}
            </label>
            <button
              type="button"
              className="btn-secondary ms-auto"
              onClick={() =>
                void act(async () => {
                  const r = await call<{ path: string }>("POST", `doc/${id}/do/link`, {
                    days,
                    level: linkLevel,
                    can_download: download,
                  });
                  setFresh(r.path);
                  setCopied(false);
                })
              }
            >
              {w.makeLink}
            </button>
          </div>
          {address && (
            <div className="mt-3 rounded-md bg-brand-subtle p-3 text-sm">
              <p>{w.linkOnce}</p>
              <div className="mt-2 flex gap-2">
                <input
                  readOnly
                  className="input"
                  aria-label={w.links}
                  value={address}
                  onFocus={(e) => e.target.select()}
                />
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => void navigator.clipboard.writeText(address).then(() => setCopied(true))}
                >
                  <Copy className="size-4" aria-hidden />
                  {copied ? w.copied : w.copy}
                </button>
              </div>
            </div>
          )}
          <ul className="mt-3 grid gap-2">
            {data.links.map((l) => (
              <li key={l.id} className="flex items-center gap-2 text-sm">
                <span className="me-auto">
                  {w[l.level as ShareRow["level"]]}, {fill(w.expires, { n: dateText(l.expires_at, locale) })},{" "}
                  {fill(w.uses, { n: l.uses })}
                </span>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => void act(() => call("DELETE", `link/${l.id}`))}
                >
                  {w.revoke}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </Dialog>
  );
}

function Row({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
  return (
    <li>
      <button
        type="button"
        onClick={onClick}
        className="flex w-full items-center gap-2 px-3 py-1.5 text-start text-sm hover:bg-gray-100 dark:hover:bg-gray-800 pointer-coarse:py-3"
      >
        {children}
      </button>
    </li>
  );
}
