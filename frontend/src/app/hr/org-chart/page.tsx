import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Organigramme" };

type Person = { id: number; name: string; interim: boolean; match: boolean };
type Position = { id: number; title: string; head: boolean; people: Person[]; match: boolean };
type Node = {
  id: number;
  name: string;
  code: string;
  positions: Position[];
  children: Node[];
  headcount: number;
  vacant: number;
  match: boolean;
};
type Chart = { roots: Node[]; headcount: number; vacant: number; units: number; can_manage: boolean };

function Box({ n, q, depth }: { n: Node; q: string; depth: number }) {
  const head = n.positions.find((p) => p.head);
  const rest = n.positions.filter((p) => p !== head);
  const hit = q !== "" && n.match;
  return (
    <li className="flex flex-col items-center">
      <details open={depth < 2 || hit} className="group flex flex-col items-center">
        <summary
          className={`card w-56 cursor-pointer list-none p-3 text-center text-sm ${hit ? "border-brand ring-2 ring-brand/30" : ""}`}
        >
          <span className="block font-semibold">{n.name}</span>
          {head && (
            <span className="mt-1 block text-xs">
              <span className="text-muted">{head.title}</span>
              <span className="block font-medium">
                {head.people.length
                  ? head.people.map((p) => p.name + (p.interim ? " (intérim)" : "")).join(", ")
                  : "poste vacant"}
              </span>
            </span>
          )}
          <span className="mt-1 block text-xs text-muted">
            {n.headcount} personne(s){n.vacant > 0 && ` · ${n.vacant} vacant(s)`}
            {n.children.length > 0 && " · ▾"}
          </span>
        </summary>
        {rest.length > 0 && (
          <ul className="mt-1 w-56 rounded-md border border-line bg-surface p-2 text-xs">
            {rest.map((p) => (
              <li
                key={p.id}
                className={`py-0.5 ${p.match || p.people.some((x) => x.match) ? "font-semibold text-brand" : ""}`}
              >
                <span className="text-muted">{p.title} : </span>
                {p.people.length ? (
                  p.people.map((x) => x.name + (x.interim ? " (intérim)" : "")).join(", ")
                ) : (
                  <span className="text-warning">vacant</span>
                )}
              </li>
            ))}
          </ul>
        )}
        {n.children.length > 0 && (
          <ul className="relative mt-4 flex gap-4 pt-4 before:absolute before:top-0 before:left-1/2 before:h-4 before:border-l before:border-line">
            {n.children.map((c) => (
              <Box key={c.id} n={c} q={q} depth={depth + 1} />
            ))}
          </ul>
        )}
      </details>
    </li>
  );
}

/** Add-on hr_org_chart: the entity's organisation chart drawn as a tree, with a people search. */
export default async function OrgChartPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q = "" } = await searchParams;
  let d: Chart;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    d = await request("GET", `/hr_org_chart/chart?entity=${entity.id}&q=${encodeURIComponent(q)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "RH", href: "/hr" }, { label: "Organigramme" }]} />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-xl font-semibold">Organigramme</h1>
          <span className="text-sm text-muted">
            {d.units} unité(s) · {d.headcount} personne(s) · {d.vacant} poste(s) vacant(s)
          </span>
          <form className="ml-auto flex gap-2">
            <input
              name="q"
              defaultValue={q}
              placeholder="Chercher une personne ou un poste"
              aria-label="Chercher"
              className="input w-64 text-sm"
            />
            <button className="btn-secondary">Chercher</button>
          </form>
          {d.can_manage && (
            <Link href="/organization" className="btn-secondary">
              Modifier la structure
            </Link>
          )}
        </div>
        <div className="overflow-x-auto pb-4">
          <ul className="mx-auto flex w-max gap-6">
            {d.roots.map((r) => (
              <Box key={r.id} n={r} q={q} depth={0} />
            ))}
          </ul>
        </div>
      </div>
    </>
  );
}
