"use client";

import { ArrowLeft, Phone, Printer, Search } from "lucide-react";
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";

import { OfflineBar } from "@/components/offline-bar";
import { enqueue, nextLocalNumber, readSnapshot, saveSnapshot, subscribeOffline, type OfflineOp } from "@/lib/offline";
import { fetchSnapshot } from "@/lib/offline-actions";

type Account = { id: string; number: string; product: string; balance: string; status: string; term: boolean };
type LoanRow = {
  id: string;
  number: string;
  outstanding: string;
  late: string;
  days_late: number;
  next_date: string | null;
  next_amount: string;
};
type MemberRow = { id: string; number: string; name: string; phone: string; accounts: Account[]; loans: LoanRow[] };
export type MfSnapshot = {
  taken_at: string;
  entity_name: string;
  currency: string;
  session_open: boolean;
  session_required: boolean;
  can_deposit: boolean;
  can_repay: boolean;
  members: MemberRow[];
};
type Receipt = { number: string; at: string; member: string; what: string; amount: number };

const APP = "microfinance";
const num = (s: string | number | null | undefined) => Number(s ?? 0) || 0;

export function AgentApp({ entity, initial }: { entity: number; initial: MfSnapshot | null }) {
  useEffect(() => {
    const kept = readSnapshot<MfSnapshot>(APP, entity);
    if (initial && (!kept || kept.taken_at < initial.taken_at)) saveSnapshot(APP, entity, initial);
  }, [entity, initial]);
  const raw = useSyncExternalStore(
    subscribeOffline,
    () =>
      `${localStorage.getItem(`omni.offline.${APP}.${entity}.snapshot`) ?? "null"}§${localStorage.getItem(`omni.offline.${APP}.${entity}.outbox`) ?? "[]"}`,
    () => `${JSON.stringify(initial)}§[]`,
  );
  const [snapRaw, outRaw] = raw.split("§");
  const snap = (JSON.parse(snapRaw) as MfSnapshot | null) ?? initial;
  const outbox = JSON.parse(outRaw) as OfflineOp[];
  const refresh = useCallback(async () => {
    const s = await fetchSnapshot<MfSnapshot>(APP, entity);
    if (s) saveSnapshot(APP, entity, s);
  }, [entity]);
  const [q, setQ] = useState("");
  const [memberId, setMemberId] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const money = new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: snap?.currency || "XAF",
    maximumFractionDigits: 0,
  });

  if (!snap)
    return (
      <main className="mx-auto max-w-xl p-4">
        <p className="card p-4">
          Aucune copie de vos membres sur ce téléphone. Ouvrez cette page une fois avec le réseau.
        </p>
      </main>
    );

  // amounts noted on the phone and not yet sent
  const pendingBy = new Map<string, number>();
  let total = 0;
  for (const o of outbox) {
    const key = String(o.data.account ?? o.data.loan);
    pendingBy.set(key, (pendingBy.get(key) ?? 0) + num(o.data.amount as string));
    total += num(o.data.amount as string);
  }
  const member = snap.members.find((m) => m.id === memberId) ?? null;
  const shown = snap.members.filter(
    (m) => !q || `${m.name} ${m.number} ${m.phone}`.toLowerCase().includes(q.toLowerCase()),
  );

  const record = (kind: "deposit" | "repay", target: { id: string; number: string }, amount: number, m: MemberRow) => {
    const number = nextLocalNumber(APP, entity, "R");
    const what = kind === "deposit" ? `Dépôt sur ${target.number}` : `Remboursement du prêt ${target.number}`;
    enqueue(
      APP,
      entity,
      kind,
      { [kind === "deposit" ? "account" : "loan"]: target.id, amount: String(amount), receipt: number },
      `${what} — ${m.name} (${money.format(amount)})`,
    );
    setReceipt({ number, at: new Date().toLocaleString("fr-FR"), member: m.name, what, amount });
  };

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 p-4">
      <header>
        <h1 className="text-xl font-semibold">Collecte — {snap.entity_name}</h1>
        <p className="text-xs text-muted">
          Copie du {new Date(snap.taken_at).toLocaleString("fr-FR")} · {snap.members.length} membre(s)
          {total > 0 && ` · ${money.format(total)} collectés, pas encore envoyés`}
        </p>
      </header>
      <OfflineBar app={APP} entity={entity} scope="/collection" onSynced={refresh} />
      {snap.session_required && !snap.session_open && (
        <p className="card border-warning p-3 text-sm text-warning-text">
          Votre journée de caisse n&apos;est pas ouverte : les opérations en espèces seront refusées à l&apos;envoi.
          Faites-la ouvrir avant de partir.
        </p>
      )}
      {member ? (
        <MemberView
          m={member}
          snap={snap}
          money={money}
          pendingBy={pendingBy}
          onBack={() => setMemberId(null)}
          onRecord={(kind, target, amount) => record(kind, target, amount, member)}
        />
      ) : (
        <>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
            <input
              className="input pl-9"
              placeholder="Nom, numéro ou téléphone du membre"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <ul className="card divide-y divide-line">
            {shown.slice(0, 200).map((m) => {
              const late = m.loans.reduce((a, l) => a + num(l.late), 0);
              return (
                <li key={m.id}>
                  <button
                    type="button"
                    className="flex w-full items-center gap-3 p-3 text-left hover:bg-surface-hover"
                    onClick={() => setMemberId(m.id)}
                  >
                    <span className="flex-1">
                      <span className="block font-medium">{m.name}</span>
                      <span className="text-xs text-muted">
                        {m.number} · {m.accounts.length} compte(s) · {m.loans.length} prêt(s)
                      </span>
                    </span>
                    {late > 0 && <span className="text-xs text-danger">Retard {money.format(late)}</span>}
                  </button>
                </li>
              );
            })}
            {!shown.length && <li className="p-3 text-sm text-muted">Aucun membre.</li>}
          </ul>
        </>
      )}
      {receipt && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 print:static print:bg-transparent">
          <div className="card flex w-full max-w-xs flex-col gap-2 p-4 font-mono text-sm">
            <p className="text-center font-semibold">{snap.entity_name}</p>
            <p className="text-center">Reçu {receipt.number}</p>
            <p className="text-center text-xs">{receipt.at}</p>
            <hr />
            <p>{receipt.member}</p>
            <p>{receipt.what}</p>
            <p className="flex justify-between font-semibold">
              <span>Montant</span>
              <span>{money.format(receipt.amount)}</span>
            </p>
            <p className="text-xs">
              Opération enregistrée par l&apos;agent ; elle sera confirmée par l&apos;institution.
            </p>
            <div className="mt-2 flex gap-2 print:hidden">
              <button type="button" className="btn-secondary flex-1" onClick={() => window.print()}>
                <Printer className="size-4" aria-hidden /> Imprimer
              </button>
              <button type="button" className="btn-primary flex-1" onClick={() => setReceipt(null)}>
                Fermer
              </button>
            </div>
          </div>
        </div>
      )}
    </main>
  );
}

function MemberView({
  m,
  snap,
  money,
  pendingBy,
  onBack,
  onRecord,
}: {
  m: MemberRow;
  snap: MfSnapshot;
  money: Intl.NumberFormat;
  pendingBy: Map<string, number>;
  onBack: () => void;
  onRecord: (kind: "deposit" | "repay", target: { id: string; number: string }, amount: number) => void;
}) {
  return (
    <section className="flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <button type="button" className="btn-ghost h-9" onClick={onBack}>
          <ArrowLeft className="size-4" aria-hidden /> Membres
        </button>
        <h2 className="flex-1 font-semibold">
          {m.name} <span className="text-sm font-normal text-muted">{m.number}</span>
        </h2>
        {m.phone && (
          <a className="btn-secondary h-9" href={`tel:${m.phone}`}>
            <Phone className="size-4" aria-hidden /> Appeler
          </a>
        )}
      </div>
      {snap.can_deposit &&
        m.accounts
          .filter((a) => !a.term)
          .map((a) => (
            <Entry
              key={a.id}
              title={`Épargne ${a.number} · ${a.product}`}
              detail={`Solde ${money.format(num(a.balance) + (pendingBy.get(a.id) ?? 0))}${pendingBy.get(a.id) ? " (dont dépôts non envoyés)" : ""}`}
              action="Noter le dépôt"
              onDone={(amount) => onRecord("deposit", a, amount)}
            />
          ))}
      {snap.can_repay &&
        m.loans.map((l) => (
          <Entry
            key={l.id}
            title={`Prêt ${l.number}`}
            detail={[
              `Reste dû ${money.format(num(l.outstanding) - (pendingBy.get(l.id) ?? 0))}`,
              l.next_date &&
                `Échéance du ${new Date(l.next_date).toLocaleDateString("fr-FR")} : ${money.format(num(l.next_amount))}`,
              l.days_late > 0 && `${l.days_late} jour(s) de retard`,
            ]
              .filter(Boolean)
              .join(" · ")}
            suggested={num(l.late) || num(l.next_amount)}
            action="Noter le remboursement"
            onDone={(amount) => onRecord("repay", l, amount)}
          />
        ))}
      {!m.accounts.length && !m.loans.length && <p className="card p-3 text-sm">Aucun compte ni prêt en cours.</p>}
    </section>
  );
}

function Entry({
  title,
  detail,
  action,
  suggested,
  onDone,
}: {
  title: string;
  detail: string;
  action: string;
  suggested?: number;
  onDone: (amount: number) => void;
}) {
  const [amount, setAmount] = useState(suggested ? String(suggested) : "");
  const [error, setError] = useState("");
  return (
    <div className="card flex flex-col gap-2 p-3">
      <p className="font-medium">{title}</p>
      <p className="text-sm text-muted">{detail}</p>
      <div className="flex gap-2">
        <input
          className="input flex-1"
          inputMode="decimal"
          placeholder="Montant"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
        <button
          type="button"
          className="btn-primary"
          onClick={() => {
            const v = Number(amount.replace(/\s/g, "").replace(",", "."));
            if (!(v > 0)) return setError("Saisissez un montant positif.");
            setError("");
            onDone(v);
            setAmount("");
          }}
        >
          {action}
        </button>
      </div>
      {error && <p className="text-sm text-danger">{error}</p>}
    </div>
  );
}
