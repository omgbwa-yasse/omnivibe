"use client";

import { useEffect, useState } from "react";

import { call, OfficeError } from "./api";
import { Dialog } from "./dialog";
import { fill, type Words } from "./text";
import type { Person } from "./types";

type Owner = Person & { documents: number };

/** An administrator gives the documents of someone who leaves to another person, without opening them (RG16). */
export function HandOver({ entity, w, onClose }: { entity: number; w: Words; onClose: () => void }) {
  const [owners, setOwners] = useState<Owner[]>([]);
  const [found, setFound] = useState<Person[]>([]);
  const [q, setQ] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [note, setNote] = useState<{ ok?: string; error?: string }>({});

  const fail = (e: unknown) => setNote({ error: (e instanceof OfficeError && e.message) || w.error });
  useEffect(() => {
    call<{ owners: Owner[] }>("GET", `hand-over?entity=${entity}`)
      .then((r) => setOwners(r.owners))
      .catch(() => setOwners([]));
  }, [entity]);
  useEffect(() => {
    const timer = setTimeout(() => {
      call<{ people: Person[] }>("GET", `people?entity=${entity}&q=${encodeURIComponent(q)}`)
        .then((r) => setFound(r.people))
        .catch(() => setFound([]));
    }, 200);
    return () => clearTimeout(timer);
  }, [entity, q]);

  return (
    <Dialog title={w.handOver} closeLabel={w.close} onClose={onClose}>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          call<{ documents: number }>("POST", `hand-over?entity=${entity}`, { from: Number(from), to: Number(to) })
            .then((r) => {
              setNote({ ok: fill(w.transferred, { n: r.documents }) });
              setOwners((all) => all.filter((o) => String(o.id) !== from));
              setFrom("");
            })
            .catch(fail);
        }}
      >
        <p className="text-sm text-muted">{w.handOverHint}</p>
        <label className="grid gap-1 text-sm">
          {w.from}
          <select className="input" required value={from} onChange={(e) => setFrom(e.target.value)}>
            <option value="">{w.choosePerson}</option>
            {owners.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name} ({o.documents})
              </option>
            ))}
          </select>
        </label>
        <fieldset className="grid gap-1 text-sm">
          <legend>{w.to}</legend>
          <input
            type="search"
            className="input"
            aria-label={w.choosePerson}
            placeholder={w.choosePerson}
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <div className="max-h-44 overflow-y-auto rounded-md border border-line p-1">
            {found
              .filter((p) => String(p.id) !== from)
              .map((p) => (
                <label
                  key={p.id}
                  className="flex items-center gap-2 rounded px-2 py-1.5 hover:bg-gray-100 dark:hover:bg-gray-800"
                >
                  <input
                    type="radio"
                    name="to"
                    required
                    checked={to === String(p.id)}
                    onChange={() => setTo(String(p.id))}
                  />
                  {p.name} <span className="text-xs text-muted">@{p.username}</span>
                </label>
              ))}
          </div>
        </fieldset>
        {note.error && (
          <p role="alert" className="text-sm text-danger-text">
            {note.error}
          </p>
        )}
        {note.ok && (
          <p role="status" className="text-sm">
            {note.ok}
          </p>
        )}
        <button className="btn-primary justify-self-start" disabled={!from || !to || from === to}>
          {w.transfer}
        </button>
      </form>
    </Dialog>
  );
}
