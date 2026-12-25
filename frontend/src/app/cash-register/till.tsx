"use client";

import { Minus, Plus, Printer, Search, Trash2 } from "lucide-react";
import { Picker } from "@/components/picker";
import { useCallback, useEffect, useMemo, useState, useSyncExternalStore } from "react";

import { OfflineBar } from "@/components/offline-bar";
import {
  enqueue,
  nextLocalNumber,
  readApplied,
  readSnapshot,
  saveSnapshot,
  subscribeOffline,
  type OfflineOp,
} from "@/lib/offline";
import { fetchSnapshot } from "@/lib/offline-actions";

export type PosProduct = {
  id: string;
  code: string;
  name: string;
  price: string;
  barcode: string;
  kind: string;
  category: string;
  stock: string | null;
};
export type PosSnapshot = {
  taken_at: string;
  entity_name: string;
  currency: string;
  registers: {
    id: number;
    name: string;
    warehouse: string;
    session: { id: number; opened_at: string; opening_cash: string; expected_cash: string } | null;
  }[];
  products: PosProduct[];
  customers: { id: number; name: string; phone: string }[];
  methods: { id: string; label: string }[];
};
type Line = { product: PosProduct; quantity: number };
type Receipt = {
  number: string;
  at: string;
  lines: Line[];
  total: number;
  paid: number;
  change: number;
  method: string;
};

const APP = "pos";
const num = (s: string | number | null | undefined) => Number(s ?? 0) || 0;

export function Till({ entity, initial }: { entity: number; initial: PosSnapshot | null }) {
  // the newest copy wins: the one the page brought (network) or the one kept on the device
  useEffect(() => {
    const kept = readSnapshot<PosSnapshot>(APP, entity);
    if (initial && (!kept || kept.taken_at < initial.taken_at)) saveSnapshot(APP, entity, initial);
  }, [entity, initial]);
  const raw = useSyncExternalStore(
    subscribeOffline,
    () =>
      `${localStorage.getItem(`omni.offline.${APP}.${entity}.snapshot`) ?? "null"}§${localStorage.getItem(`omni.offline.${APP}.${entity}.outbox`) ?? "[]"}`,
    () => `${JSON.stringify(initial)}§[]`,
  );
  const [snapRaw, outRaw] = raw.split("§");
  const snap = (JSON.parse(snapRaw) as PosSnapshot | null) ?? initial;
  const outbox = JSON.parse(outRaw) as OfflineOp[];

  const refresh = useCallback(async () => {
    const s = await fetchSnapshot<PosSnapshot>(APP, entity);
    if (s) saveSnapshot(APP, entity, s);
  }, [entity]);

  const [regId, setRegId] = useState<number | null>(null);
  const register = snap?.registers.find((r) => r.id === regId) ?? snap?.registers[0] ?? null;

  if (!snap)
    return (
      <main className="mx-auto flex max-w-xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Caisse</h1>
        <p className="card p-4">
          Aucune copie du catalogue sur cet appareil. Ouvrez cette page une première fois avec le réseau.
        </p>
      </main>
    );

  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-4 p-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Caisse — {snap.entity_name}</h1>
          <p className="text-xs text-muted">Catalogue du {new Date(snap.taken_at).toLocaleString("fr-FR")}</p>
        </div>
        {snap.registers.length > 1 && (
          <select
            className="input w-auto"
            value={register?.id ?? ""}
            onChange={(e) => setRegId(Number(e.target.value))}
            aria-label="Caisse"
          >
            {snap.registers.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        )}
      </header>
      <OfflineBar app={APP} entity={entity} scope="/cash-register" onSynced={refresh} />
      {!register ? (
        <p className="card p-4">Aucune caisse n&apos;est déclarée pour cette entité (application Point de vente).</p>
      ) : (
        <Register key={register.id} entity={entity} snap={snap} register={register} outbox={outbox} />
      )}
    </main>
  );
}

function Register({
  entity,
  snap,
  register,
  outbox,
}: {
  entity: number;
  snap: PosSnapshot;
  register: PosSnapshot["registers"][number];
  outbox: OfflineOp[];
}) {
  const money = useMemo(
    () =>
      new Intl.NumberFormat("fr-FR", { style: "currency", currency: snap.currency || "XAF", maximumFractionDigits: 0 }),
    [snap.currency],
  );
  const mine = outbox.filter((o) => o.data.register === register.id);
  // state of the session: the server copy, then what was done on this device since
  let open = register.session !== null;
  let expected = num(register.session?.expected_cash);
  for (const o of mine) {
    if (o.kind === "open") {
      open = true;
      expected = num(o.data.opening_cash as string);
    } else if (o.kind === "close") open = false;
    else if (o.kind === "sale") {
      const cash = ((o.data.payments as { method: string; amount: string }[]) ?? [])
        .filter((p) => p.method === "cash")
        .reduce((a, p) => a + num(p.amount), 0);
      expected += cash - num(o.data.change as string);
    }
  }
  const sold = new Map<string, number>();
  for (const o of outbox.filter((x) => x.kind === "sale"))
    for (const l of (o.data.lines as { product: string; quantity: number }[]) ?? [])
      sold.set(l.product, (sold.get(l.product) ?? 0) + num(l.quantity));

  if (!open) return <OpenForm entity={entity} register={register} money={money} />;
  return (
    <Sale
      entity={entity}
      snap={snap}
      register={register}
      money={money}
      expected={expected}
      sold={sold}
      pending={mine}
    />
  );
}

function OpenForm({
  entity,
  register,
  money,
}: {
  entity: number;
  register: PosSnapshot["registers"][number];
  money: Intl.NumberFormat;
}) {
  const [cash, setCash] = useState("0");
  return (
    <section className="card mx-auto flex w-full max-w-md flex-col gap-3 p-4">
      <h2 className="font-semibold">Ouvrir la caisse {register.name}</h2>
      <label className="flex flex-col gap-1 text-sm">
        Fond de caisse ({money.resolvedOptions().currency})
        <input className="input" inputMode="decimal" value={cash} onChange={(e) => setCash(e.target.value)} />
      </label>
      <button
        type="button"
        className="btn-primary"
        onClick={() =>
          enqueue(
            APP,
            entity,
            "open",
            { register: register.id, opening_cash: cash || "0" },
            `Ouverture de ${register.name}`,
          )
        }
      >
        Ouvrir la session
      </button>
    </section>
  );
}

function Sale({
  entity,
  snap,
  register,
  money,
  expected,
  sold,
  pending,
}: {
  entity: number;
  snap: PosSnapshot;
  register: PosSnapshot["registers"][number];
  money: Intl.NumberFormat;
  expected: number;
  sold: Map<string, number>;
  pending: OfflineOp[];
}) {
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [lines, setLines] = useState<Line[]>([]);
  const [method, setMethod] = useState("cash");
  const [paid, setPaid] = useState("");
  const [customer, setCustomer] = useState("");
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [closing, setClosing] = useState(false);

  const cats = [...new Set(snap.products.map((p) => p.category).filter(Boolean))];
  const shown = snap.products.filter(
    (p) =>
      (!cat || p.category === cat) &&
      (!q || `${p.name} ${p.code} ${p.barcode}`.toLowerCase().includes(q.toLowerCase())),
  );
  const left = (p: PosProduct) => (p.stock === null ? null : num(p.stock) - (sold.get(p.id) ?? 0));
  const total = lines.reduce((a, l) => a + l.quantity * num(l.product.price), 0);
  const given = paid === "" ? total : num(paid);

  const add = (p: PosProduct) =>
    setLines((ls) => {
      const i = ls.findIndex((l) => l.product.id === p.id);
      if (i < 0) return [...ls, { product: p, quantity: 1 }];
      return ls.map((l, n) => (n === i ? { ...l, quantity: l.quantity + 1 } : l));
    });
  const bump = (id: string, d: number) =>
    setLines((ls) =>
      ls.map((l) => (l.product.id === id ? { ...l, quantity: l.quantity + d } : l)).filter((l) => l.quantity > 0),
    );

  const scan = (e: React.FormEvent) => {
    e.preventDefault();
    const hit =
      snap.products.find((p) => p.barcode && p.barcode === q.trim()) ?? (shown.length === 1 ? shown[0] : null);
    if (hit) {
      add(hit);
      setQ("");
    }
  };

  const pay = () => {
    setError("");
    if (!lines.length) return setError("Le ticket est vide.");
    if (given < total) return setError(`Montant reçu insuffisant : il manque ${money.format(total - given)}.`);
    if (method !== "cash" && given > total) return setError("Seules les espèces donnent lieu à un rendu de monnaie.");
    if (method === "credit" && !customer) return setError("Un paiement à crédit exige un client.");
    const number = nextLocalNumber(APP, entity, "H");
    const change = given - total;
    enqueue(
      APP,
      entity,
      "sale",
      {
        register: register.id,
        local_number: number,
        customer: customer ? Number(customer) : null,
        change: String(change),
        lines: lines.map((l) => ({ product: l.product.id, quantity: l.quantity, unit_price: l.product.price })),
        payments: [{ method, amount: String(given) }],
      },
      `Ticket ${number} (${money.format(total)})`,
    );
    setReceipt({ number, at: new Date().toLocaleString("fr-FR"), lines, total, paid: given, change, method });
    setLines([]);
    setPaid("");
    setCustomer("");
    setMethod("cash");
  };

  if (closing)
    return (
      <CloseForm
        entity={entity}
        register={register}
        money={money}
        expected={expected}
        onCancel={() => setClosing(false)}
      />
    );

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
      <section className="flex flex-col gap-3">
        <form onSubmit={scan} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
            <input
              className="input pl-9"
              placeholder="Rechercher ou scanner un code-barres"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              autoFocus
            />
          </div>
        </form>
        {cats.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {["", ...cats].map((c) => (
              <button
                key={c || "all"}
                type="button"
                className={cat === c ? "btn-primary h-8 text-xs" : "btn-secondary h-8 text-xs"}
                onClick={() => setCat(c)}
              >
                {c || "Tout"}
              </button>
            ))}
          </div>
        )}
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-4">
          {shown.slice(0, 120).map((p) => {
            const l = left(p);
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => add(p)}
                className="card flex min-h-20 flex-col items-start gap-1 p-3 text-left hover:border-primary"
              >
                <span className="text-sm font-medium">{p.name}</span>
                <span className="text-sm">{money.format(num(p.price))}</span>
                {l !== null && <span className={`text-xs ${l <= 0 ? "text-danger" : "text-muted"}`}>Stock : {l}</span>}
              </button>
            );
          })}
          {!shown.length && <p className="text-sm text-muted">Aucun article.</p>}
        </div>
      </section>

      <aside className="card flex h-fit flex-col gap-3 p-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">{register.name}</h2>
          <button type="button" className="btn-ghost h-8 text-xs" onClick={() => setClosing(true)}>
            Clôturer la caisse
          </button>
        </div>
        {lines.length === 0 ? (
          <p className="text-sm text-muted">Touchez un article pour l&apos;ajouter au ticket.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {lines.map((l) => (
              <li key={l.product.id} className="flex items-center gap-2 text-sm">
                <span className="flex-1">{l.product.name}</span>
                <button
                  type="button"
                  className="btn-ghost size-8 p-0"
                  onClick={() => bump(l.product.id, -1)}
                  aria-label="Retirer un"
                >
                  {l.quantity === 1 ? (
                    <Trash2 className="size-4" aria-hidden />
                  ) : (
                    <Minus className="size-4" aria-hidden />
                  )}
                </button>
                <span className="w-6 text-center">{l.quantity}</span>
                <button
                  type="button"
                  className="btn-ghost size-8 p-0"
                  onClick={() => bump(l.product.id, 1)}
                  aria-label="Ajouter un"
                >
                  <Plus className="size-4" aria-hidden />
                </button>
                <span className="w-24 text-right">{money.format(l.quantity * num(l.product.price))}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="flex justify-between border-t pt-2 text-lg font-semibold">
          <span>Total</span>
          <span>{money.format(total)}</span>
        </p>
        <div className="flex flex-wrap gap-2">
          {snap.methods.map((m) => (
            <button
              key={m.id}
              type="button"
              className={method === m.id ? "btn-primary h-9 text-xs" : "btn-secondary h-9 text-xs"}
              onClick={() => setMethod(m.id)}
            >
              {m.label}
            </button>
          ))}
        </div>
        <label className="flex flex-col gap-1 text-sm">
          Montant reçu
          <input
            className="input"
            inputMode="decimal"
            placeholder={String(total)}
            value={paid}
            onChange={(e) => setPaid(e.target.value)}
          />
        </label>
        {given > total && method === "cash" && <p className="text-sm">Rendu : {money.format(given - total)}</p>}
        <label className="flex flex-col gap-1 text-sm">
          Client {method === "credit" ? "(obligatoire)" : "(facultatif)"}
          <Picker
            options={snap.customers.map((c) => ({ value: c.id, label: c.name }))}
            value={customer}
            onChange={setCustomer}
            placeholder="—"
            label="Client"
          />
        </label>
        {error && <p className="text-sm text-danger">{error}</p>}
        <button type="button" className="btn-primary h-12 text-base" onClick={pay}>
          Encaisser {money.format(total)}
        </button>
        <p className="text-xs text-muted">
          Espèces attendues en caisse : {money.format(expected)}
          {pending.length > 0 && ` — ${pending.length} opération(s) pas encore envoyée(s)`}
        </p>
      </aside>
      {receipt && (
        <ReceiptView
          entity={entity}
          receipt={receipt}
          money={money}
          name={snap.entity_name}
          methods={snap.methods}
          onClose={() => setReceipt(null)}
        />
      )}
    </div>
  );
}

function ReceiptView({
  entity,
  receipt,
  money,
  name,
  methods,
  onClose,
}: {
  entity: number;
  receipt: Receipt;
  money: Intl.NumberFormat;
  name: string;
  methods: { id: string; label: string }[];
  onClose: () => void;
}) {
  const applied = useSyncExternalStore(
    subscribeOffline,
    () => {
      const hit = Object.values(readApplied(APP, entity)).find((r) => r.local_number === receipt.number);
      return (hit?.number as string) ?? "";
    },
    () => "",
  );
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 print:static print:bg-transparent">
      <div className="card flex w-full max-w-xs flex-col gap-2 p-4 font-mono text-sm print:shadow-none">
        <p className="text-center font-semibold">{name}</p>
        <p className="text-center">Ticket {receipt.number}</p>
        {applied && <p className="text-center text-xs">N° serveur : {applied}</p>}
        <p className="text-center text-xs">{receipt.at}</p>
        <hr />
        {receipt.lines.map((l) => (
          <p key={l.product.id} className="flex justify-between gap-2">
            <span>
              {l.quantity} × {l.product.name}
            </span>
            <span>{money.format(l.quantity * num(l.product.price))}</span>
          </p>
        ))}
        <hr />
        <p className="flex justify-between font-semibold">
          <span>Total</span>
          <span>{money.format(receipt.total)}</span>
        </p>
        <p className="flex justify-between">
          <span>{methods.find((m) => m.id === receipt.method)?.label}</span>
          <span>{money.format(receipt.paid)}</span>
        </p>
        {receipt.change > 0 && (
          <p className="flex justify-between">
            <span>Rendu</span>
            <span>{money.format(receipt.change)}</span>
          </p>
        )}
        <div className="mt-2 flex gap-2 print:hidden">
          <button type="button" className="btn-secondary flex-1" onClick={() => window.print()}>
            <Printer className="size-4" aria-hidden /> Imprimer
          </button>
          <button type="button" className="btn-primary flex-1" onClick={onClose}>
            Nouveau ticket
          </button>
        </div>
      </div>
    </div>
  );
}

function CloseForm({
  entity,
  register,
  money,
  expected,
  onCancel,
}: {
  entity: number;
  register: PosSnapshot["registers"][number];
  money: Intl.NumberFormat;
  expected: number;
  onCancel: () => void;
}) {
  const [counted, setCounted] = useState("");
  const [reason, setReason] = useState("");
  const diff = counted === "" ? 0 : num(counted) - expected;
  return (
    <section className="card mx-auto flex w-full max-w-md flex-col gap-3 p-4">
      <h2 className="font-semibold">Clôturer la caisse {register.name}</h2>
      <p className="text-sm">Espèces attendues : {money.format(expected)}</p>
      <label className="flex flex-col gap-1 text-sm">
        Espèces comptées
        <input
          className="input"
          inputMode="decimal"
          value={counted}
          onChange={(e) => setCounted(e.target.value)}
          autoFocus
        />
      </label>
      {counted !== "" && diff !== 0 && (
        <p className={`text-sm ${diff < 0 ? "text-danger" : ""}`}>Écart : {money.format(diff)}</p>
      )}
      <label className="flex flex-col gap-1 text-sm">
        Motif de l&apos;écart
        <input className="input" value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      <div className="flex gap-2">
        <button type="button" className="btn-secondary flex-1" onClick={onCancel}>
          Annuler
        </button>
        <button
          type="button"
          className="btn-primary flex-1"
          disabled={counted === ""}
          onClick={() => {
            enqueue(
              APP,
              entity,
              "close",
              { register: register.id, counted_cash: counted, reason },
              `Clôture de ${register.name}`,
            );
            onCancel();
          }}
        >
          Clôturer
        </button>
      </div>
    </section>
  );
}
