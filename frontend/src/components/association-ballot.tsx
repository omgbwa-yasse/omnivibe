"use client";

import { useState, useTransition } from "react";
import Link from "next/link";

import { memberAction } from "@/app/association/[slug]/member-actions";

export type Ballot = {
  id: number;
  title: string;
  starts_at: string;
  ends_at: string;
  status: string;
  election_status: string;
  phase: "open" | "upcoming" | "closed";
  secret: boolean;
  two_factor: boolean;
  voted: boolean;
  can_vote: boolean;
  offices: {
    id: number;
    name: string;
    /** `candidate` is null for a blank vote; counts are known once the results are proclaimed. */
    choices: { id: number | null; candidate: string | null; votes?: number; elected?: boolean }[];
  }[];
};

/** One online ballot: its dates, then the ballot paper, the proof of vote or the proclaimed results. */
export function AssociationBallot({
  ballot,
  member,
  period,
  en,
}: {
  ballot: Ballot;
  member: number;
  period: string;
  en: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [picked, setPicked] = useState<Record<string, number>>({});
  const [code, setCode] = useState("");
  const [failure, setFailure] = useState<{ error?: string; field?: string }>({});
  const [pending, start] = useTransition();
  const complete = ballot.offices.every((o) => picked[o.id] !== undefined);
  const proclaimed = ballot.election_status === "proclaimed";

  function submit(e: React.FormEvent) {
    e.preventDefault();
    start(async () => {
      const result = await memberAction("vote", member, { ballot_id: ballot.id, choices: picked, code });
      setFailure(result);
      if (!result.error) setOpen(false);
    });
  }

  return (
    <li className="py-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-medium">{ballot.title}</p>
          <p className="mt-1 text-muted">
            {period} · {ballot.secret ? (en ? "Secret ballot" : "Vote secret") : en ? "Public ballot" : "Vote public"}
          </p>
        </div>
        {ballot.voted ? (
          <span className="rounded-full bg-success/15 px-2.5 py-1 text-xs font-medium text-success">
            {en ? "Vote recorded" : "Vote enregistré"}
          </span>
        ) : ballot.can_vote ? (
          <button type="button" aria-expanded={open} onClick={() => setOpen((v) => !v)} className="btn-primary text-xs">
            {open ? (en ? "Cancel" : "Annuler") : en ? "Vote" : "Voter"}
          </button>
        ) : ballot.phase === "open" ? (
          <span className="text-xs text-muted">
            {en ? "You are not entitled to vote" : "Vous n’avez pas le droit de vote à ce scrutin"}
          </span>
        ) : null}
      </div>

      {open && ballot.can_vote && (
        <form onSubmit={submit} className="mt-3 flex flex-col gap-4 rounded-lg border border-line p-4">
          {ballot.offices.map((office) => (
            <fieldset key={office.id}>
              <legend className="mb-1 font-medium">{office.name}</legend>
              {office.choices.map((choice) => (
                <label key={choice.id} className="flex min-h-9 cursor-pointer items-center gap-2">
                  <input
                    type="radio"
                    required
                    name={`ballot-${ballot.id}-${office.id}`}
                    checked={picked[office.id] === choice.id}
                    onChange={() => setPicked((p) => ({ ...p, [office.id]: choice.id as number }))}
                  />
                  {choice.candidate ?? (en ? "Blank vote" : "Vote blanc")}
                </label>
              ))}
            </fieldset>
          ))}
          {ballot.two_factor && (
            <label className="flex flex-col gap-1">
              <span>{en ? "Two-factor authentication code" : "Code de double authentification"}</span>
              <input
                value={code}
                onChange={(e) => setCode(e.target.value)}
                autoComplete="one-time-code"
                className="max-w-48 rounded-lg border border-line bg-background px-3 py-2 focus:border-brand focus:outline-none"
              />
            </label>
          )}
          {failure.error && (
            <p role="alert" className="text-danger">
              {failure.error}{" "}
              {failure.field === "two_factor" && (
                <Link href="/account/security" className="underline">
                  {en ? "Open security" : "Ouvrir la sécurité"}
                </Link>
              )}
            </p>
          )}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-muted">
              {en ? "A vote is final: it cannot be changed." : "Le vote est définitif : il ne pourra pas être modifié."}
            </p>
            <button type="submit" disabled={pending || !complete} className="btn-primary text-xs">
              {pending ? "…" : en ? "Confirm my vote" : "Confirmer mon vote"}
            </button>
          </div>
        </form>
      )}

      {ballot.phase === "closed" &&
        (proclaimed ? (
          <dl className="mt-3 grid gap-x-4 gap-y-1 sm:grid-cols-[12rem_1fr]">
            {ballot.offices.map((office) => (
              <div key={office.id} className="contents">
                <dt className="text-muted">{office.name}</dt>
                <dd>
                  {office.choices.map((c) => (
                    <p key={c.candidate} className={c.elected ? "font-medium" : "text-muted"}>
                      {c.candidate} · {c.votes} {en ? "votes" : "voix"}
                      {c.elected && ` · ${en ? "elected" : "élu(e)"}`}
                    </p>
                  ))}
                </dd>
              </div>
            ))}
          </dl>
        ) : (
          <p className="mt-2 text-xs text-muted">
            {en ? "Results not proclaimed yet." : "Résultats pas encore proclamés."}
          </p>
        ))}
    </li>
  );
}
