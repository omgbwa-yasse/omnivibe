import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { cache } from "react";

import { DocScreen } from "@/components/office/doc-screen";
import type { DocInfo } from "@/components/office/types";
import { ApiErrorState } from "@/components/ui";
import { request, type Me } from "@/lib/api";

const load = cache((id: string) => request<DocInfo>("GET", `/office/doc/${id}`));
type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const doc = /^\d+$/.test(id) ? await load(id).catch(() => null) : null;
  return { title: doc?.name ?? "Bureau" };
}

/** One document in its editor. */
export default async function DocumentPage({ params }: Props) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  let doc: DocInfo;
  let me: Me;
  try {
    [doc, me] = await Promise.all([load(id), request<Me>("GET", "/auth/me")]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <DocScreen key={doc.id} initial={doc} me={{ id: me.id, name: me.name || me.username, username: me.username }} />
  );
}
