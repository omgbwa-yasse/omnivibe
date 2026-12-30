import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { PublicView, type PublicDoc } from "@/components/office/public-view";
import { getT } from "@/i18n/server";
import { API_URL, authHeaders } from "@/lib/api";

// The address holds the secret of the link: it is neither indexed nor sent to other sites.
export const metadata: Metadata = { title: "Omni", robots: { index: false }, referrer: "no-referrer" };

/** A share link: a member of the entity goes to the document, anyone else reads it here. */
export default async function SharedDocumentPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const { locale } = await getT();
  let doc: (PublicDoc & { document_id?: number }) | null = null;
  let message = locale === "en" ? "This link is no longer valid." : "Ce lien n'est plus valable.";
  if (/^[\w-]+$/.test(token)) {
    const url = `${API_URL}/office/public/${token}`;
    let res = await fetch(url, { headers: await authHeaders(), cache: "no-store" });
    // An old session must not close a link that anyone may read.
    if (res.status === 401) res = await fetch(url, { cache: "no-store" });
    const body = await res.json().catch(() => null);
    if (res.ok) doc = body;
    else message = body?.errors?.link?.[0] ?? message;
  }
  if (doc?.document_id) redirect(`/office/${doc.document_id}`);
  if (!doc)
    return (
      <div className="flex min-h-dvh flex-col items-center justify-center gap-4 p-6 text-center">
        <p className="text-lg font-medium">{message}</p>
        <Link href={`/login?next=/office/s/${encodeURIComponent(token)}`} className="btn-secondary">
          {locale === "en" ? "Sign in" : "Se connecter"}
        </Link>
      </div>
    );
  return <PublicView doc={doc} token={token} />;
}
