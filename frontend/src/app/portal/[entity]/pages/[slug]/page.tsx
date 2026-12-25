import { notFound } from "next/navigation";

import { portalFetch } from "@/lib/portal";

export default async function PortalPage({ params }: { params: Promise<{ entity: string; slug: string }> }) {
  const { entity, slug } = await params;
  const page = await portalFetch<{ title: string; body: string }>(entity, `/pages/${slug}`).catch(() => null);
  if (!page) notFound();
  return (
    <article className="card p-6">
      <h1 className="mb-4 text-xl font-medium">{page.title}</h1>
      <div className="whitespace-pre-line">{page.body}</div>
    </article>
  );
}
