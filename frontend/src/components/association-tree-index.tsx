"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, Minus, Plus } from "lucide-react";

import { associationPortalSlug } from "@/lib/association-portal-slug";

export type SectionNode = {
  id: number;
  name: string;
  association_id: number;
  parent_id: number | null;
  children: SectionNode[];
};

export type AssociationTreeItem = {
  id: number;
  name: string;
  sections: SectionNode[];
};

function BranchItem({
  node,
  parentPath,
  depth,
}: {
  node: SectionNode;
  parentPath: string;
  depth: number;
}) {
  const [expanded, setExpanded] = useState(false);
  const hasChildren = node.children.length > 0;
  const branchSlug = associationPortalSlug(node.name, node.id);
  const currentPath = `${parentPath}/${branchSlug}`;

  return (
    <li>
      <div
        className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 hover:bg-muted/10"
        style={{ paddingInlineStart: `${depth * 1.5 + 0.75}rem` }}
      >
        <div className="flex min-w-0 items-center gap-2">
          {hasChildren ? (
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="inline-flex size-6 shrink-0 items-center justify-center rounded border border-line text-xs font-bold hover:border-brand hover:text-brand"
              aria-label={expanded ? "Réduire" : "Développer"}
            >
              {expanded ? <Minus className="size-3.5" aria-hidden /> : <Plus className="size-3.5" aria-hidden />}
            </button>
          ) : (
            <span className="inline-block size-6 shrink-0" />
          )}
          <span className="truncate text-sm font-medium">{node.name}</span>
        </div>
        <Link
          href={`/association/${currentPath.split("/")[0]}`}
          className="inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
        >
          Ouvrir
          <ArrowRight className="size-3.5 rtl:rotate-180" aria-hidden />
        </Link>
      </div>
      {hasChildren && expanded && (
        <ul className="flex flex-col">
          {node.children.map((child) => (
            <BranchItem key={child.id} node={child} parentPath={currentPath} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  );
}

export function AssociationTreeIndex({
  items,
  en,
}: {
  items: AssociationTreeItem[];
  en: boolean;
}) {
  const [openIds, setOpenIds] = useState<Record<number, boolean>>({});

  return (
    <ul className="divide-y divide-line">
      {items.map((assoc) => {
        const hasSections = assoc.sections.length > 0;
        const isOpen = !!openIds[assoc.id];
        const slug = associationPortalSlug(assoc.name, assoc.id);

        return (
          <li key={assoc.id} className="py-2">
            <div className="flex items-center justify-between gap-3 rounded-lg px-3 py-2.5 hover:bg-muted/10">
              <div className="flex min-w-0 items-center gap-2.5">
                {hasSections ? (
                  <button
                    type="button"
                    onClick={() => setOpenIds((prev) => ({ ...prev, [assoc.id]: !prev[assoc.id] }))}
                    className="inline-flex size-7 shrink-0 items-center justify-center rounded-md border border-line text-sm font-bold hover:border-brand hover:text-brand"
                    aria-label={isOpen ? "Réduire" : "Développer"}
                  >
                    {isOpen ? <Minus className="size-4" aria-hidden /> : <Plus className="size-4" aria-hidden />}
                  </button>
                ) : (
                  <span className="inline-block size-7 shrink-0" />
                )}
                <span className="truncate text-base font-semibold">{assoc.name}</span>
              </div>
              <Link href={`/association/${slug}`} className="btn-secondary shrink-0 text-xs">
                {en ? "Open" : "Ouvrir"}
                <ArrowRight className="size-3.5 rtl:rotate-180" aria-hidden />
              </Link>
            </div>
            {hasSections && isOpen && (
              <ul className="mt-1 flex flex-col">
                {assoc.sections.map((section) => (
                  <BranchItem key={section.id} node={section} parentPath={slug} depth={1} />
                ))}
              </ul>
            )}
          </li>
        );
      })}
    </ul>
  );
}
