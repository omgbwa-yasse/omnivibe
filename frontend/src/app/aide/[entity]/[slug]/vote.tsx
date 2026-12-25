"use client";

import { useState } from "react";

import { vote } from "../../actions";

export function Vote({ entity, slug }: { entity: number; slug: string }) {
  const [done, setDone] = useState(false);
  if (done) return <p className="text-sm text-success">Merci pour votre avis.</p>;
  const send = async (helpful: boolean) => {
    await vote(entity, slug, helpful);
    setDone(true);
  };
  return (
    <div className="card flex flex-wrap items-center gap-3 p-4 text-sm">
      <span className="flex-1">Cet article vous a-t-il aidé ?</span>
      <button className="btn-secondary" onClick={() => send(true)}>
        Oui
      </button>
      <button className="btn-secondary" onClick={() => send(false)}>
        Non
      </button>
    </div>
  );
}
