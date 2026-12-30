import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { AssociationTreeIndex, type AssociationTreeItem, type SectionNode } from "@/components/association-tree-index";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { list, schema } from "@/lib/apps";
import { associationContext } from "@/lib/association-context";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ApiForbiddenError } from "@/lib/outlet";

export async function generateMetadata(): Promise<Metadata> {
  const { locale } = await getT();
  return { title: locale === "en" ? "Associations" : "Associations" };
}

function buildSectionTree(rows: Record<string, unknown>[], associationId: number): SectionNode[] {
  const nodes = new Map<number, SectionNode>();
  for (const row of rows) {
    if (Number(row.association_id) !== associationId) continue;
    const id = Number(row.id);
    nodes.set(id, {
      id,
      name: String(row.name ?? row._label ?? `#${id}`),
      association_id: associationId,
      parent_id: row.parent_id ? Number(row.parent_id) : null,
      children: [],
    });
  }
  const roots: SectionNode[] = [];
  for (const node of nodes.values()) {
    if (node.parent_id && nodes.has(node.parent_id)) {
      nodes.get(node.parent_id)!.children.push(node);
    } else {
      roots.push(node);
    }
  }
  return roots;
}

export default async function AssociationsHome() {
  const { locale } = await getT();
  const en = locale === "en";
  let canManage = false;
  try {
    canManage = (await schema("associations")).rights.manage;
  } catch (error) {
    if (error instanceof ApiForbiddenError) redirect("/member/association");
    return <ApiErrorState error={error} />;
  }
  if (!canManage) redirect("/member/association");

  let entity;
  try {
    entity = await currentEntity();
    if (!entity) throw new NoEntity();
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "No entity" : error} />;
  }

  let items: AssociationTreeItem[] = [];
  try {
    const [scope, sectionsRes] = await Promise.all([
      associationContext(entity.id),
      list("associations/sections", { entity: entity.id, limit: 500 }),
    ]);
    items = scope.associations.map((assoc) => ({
      id: assoc.id,
      name: assoc.name,
      sections: buildSectionTree(sectionsRes.data, assoc.id),
    }));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }

  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Associations" }]}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Link href="/statistics?module=associations" className="btn-secondary whitespace-nowrap">
              {en ? "Statistics" : "Statistiques"}
            </Link>
            <Link href="/apps/associations/associations" className="btn-secondary whitespace-nowrap">
              {en ? "Administration" : "Administration"}
            </Link>
            <Link href="/apps/associations/associations?new=1" className="btn-primary whitespace-nowrap">
              {en ? "+ Create an association" : "+ Créer une association"}
            </Link>
          </div>
        }
      />
      {items.length === 0 ? (
        <div className="p-4">
          <EmptyState
            title={en ? "No association yet" : "Aucune association pour le moment"}
            hint={
              en
                ? "Create the association, then give a manager the rights to run it from the portal."
                : "Créez l’association, puis donnez à un gestionnaire les droits de l’animer depuis le portail."
            }
            action={
              <Link href="/apps/associations/associations?new=1" className="btn-primary">
                {en ? "Create an association" : "Créer une association"}
              </Link>
            }
          />
        </div>
      ) : (
        <main className="p-4">
          <section className="card p-4">
            <AssociationTreeIndex items={items} en={en} />
          </section>
        </main>
      )}
    </>
  );
}
