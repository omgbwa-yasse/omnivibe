import Link from "next/link";

import { formatDate } from "@/lib/labels";

export type SignRequest = {
  id: string;
  title: string;
  status: string;
  status_label: string;
  created_at: string;
  link: string;
  signers: { name: string; status: string }[];
};

const TONE: Record<string, string> = { signed: "text-success", declined: "text-danger", pending: "text-warning" };

/** Signature requests of a record (add-ons *_sign), most recent first. */
export function SignatureRequests({ rows }: { rows: SignRequest[] }) {
  if (rows.length === 0) return <p className="text-sm text-muted">Aucune demande de signature pour l&apos;instant.</p>;
  return (
    <ul className="flex flex-col gap-2">
      {rows.map((r) => (
        <li key={r.id} className="card flex flex-wrap items-baseline gap-x-3 p-3 text-sm">
          <Link href={r.link} className="flex-1 font-medium text-brand hover:underline">
            {r.title}
          </Link>
          <span className={TONE[r.status] ?? "text-muted"}>{r.status_label}</span>
          <span className="text-muted">{formatDate(r.created_at, "fr")}</span>
          <span className="w-full text-xs text-muted">
            {r.signers
              .map(
                (s) =>
                  `${s.name} (${s.status === "signed" ? "signé" : s.status === "declined" ? "refusé" : "en attente"})`,
              )
              .join(" · ")}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Fields of one signer, typed in the form (empty: the default signer). */
export function SignerFields() {
  return (
    <>
      <label className="flex flex-col text-sm">
        Signataire
        <input name="signer_name" className="input" placeholder="Nom (facultatif)" />
      </label>
      <label className="flex flex-col text-sm">
        E-mail
        <input name="signer_email" type="email" className="input" placeholder="vide : vous-même (et le client)" />
      </label>
    </>
  );
}
