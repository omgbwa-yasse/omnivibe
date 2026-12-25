"use client";

import { useEffect, useState, useTransition } from "react";

import { placeOrder, shopOptions, type Shop, type ShopItem } from "../actions";

type Opt = { value: string; label: string };

/** Pick an item, fill in the choices (some loaded from the server) and your details, then pay. */
export function ShopForm({ entity, shop, currency }: { entity: number; shop: Shop; currency: string }) {
  const [item, setItem] = useState<ShopItem | null>(shop.items.length === 1 ? shop.items[0] : null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [opts, setOpts] = useState<Record<string, Opt[]>>({});
  const [error, setError] = useState("");
  const [busy, start] = useTransition();
  const money = new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: currency || "XAF",
    maximumFractionDigits: 0,
  });

  const dynamic = shop.fields.filter((f) => f.source === "options");
  const key = item ? [item.id, ...dynamic.flatMap((f) => (f.depends ?? []).map((d) => values[d] ?? ""))].join("|") : "";
  useEffect(() => {
    if (!item) return;
    let alive = true;
    (async () => {
      const next: Record<string, Opt[]> = {};
      for (const f of dynamic) {
        const params: Record<string, string> = {};
        for (const d of f.depends ?? []) params[d] = values[d] ?? "";
        if (f.name === "destination") params.origin = values.origin ?? "";
        const ready = (f.depends ?? []).every((d) => params[d]) && (f.name !== "destination" || params.origin);
        next[f.name] = ready ? await shopOptions(entity, shop.id, item.id, f.name, params) : [];
      }
      if (alive) setOpts(next);
    })();
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, values.origin]);

  if (shop.items.length === 0) {
    return <p className="card p-6 text-center text-muted">Rien de disponible pour l&apos;instant.</p>;
  }
  const set = (name: string, v: string) => setValues((old) => ({ ...old, [name]: v }));

  return (
    <div className="flex flex-col gap-4">
      <ul className="flex flex-col gap-2" aria-label="Choix">
        {shop.items.map((it) => (
          <li key={it.id}>
            <button
              type="button"
              aria-pressed={item?.id === it.id}
              onClick={() => {
                setItem(it);
                setValues({});
                setError("");
              }}
              className={`card flex w-full flex-wrap items-center gap-3 p-4 text-start hover:border-brand ${item?.id === it.id ? "border-brand ring-2 ring-brand/30" : ""}`}
            >
              <span className="min-w-0 flex-1">
                <span className="block font-medium">{it.title}</span>
                {it.subtitle && <span className="block text-sm text-muted">{it.subtitle}</span>}
                {it.when && <span className="block text-sm text-muted">{it.when}</span>}
              </span>
              {it.price !== null && (
                <span className="font-semibold tabular-nums">{money.format(Number(it.price))}</span>
              )}
              {it.left !== null && (
                <span className={`text-xs ${it.left === 0 ? "text-red-700" : "text-muted"}`}>
                  {it.left === 0 ? "Complet" : `${it.left} place${it.left > 1 ? "s" : ""}`}
                </span>
              )}
            </button>
          </li>
        ))}
      </ul>
      {item && (
        <form
          className="card flex flex-col gap-3 p-4"
          action={(form) =>
            start(async () => {
              setError("");
              const data: Record<string, string> = { item: item.id };
              for (const [k, v] of form.entries()) data[k] = String(v);
              const r = await placeOrder(entity, shop.id, data);
              if (r?.error) setError(r.error);
            })
          }
        >
          <h2 className="font-semibold">{item.title}</h2>
          {error && (
            <p role="alert" className="rounded bg-red-50 p-2 text-sm text-red-800">
              {error}
            </p>
          )}
          {shop.fields.map((f) => {
            const id = `f-${f.name}`;
            const list = f.source === "options" ? (opts[f.name] ?? []) : (f.options ?? []);
            return (
              <label key={f.name} htmlFor={id} className="flex flex-col gap-1 text-sm">
                <span className="font-medium">
                  {f.label}
                  {f.required && <span aria-hidden> *</span>}
                </span>
                {f.type === "select" ? (
                  <select
                    id={id}
                    name={f.name}
                    required={f.required}
                    className="input"
                    value={values[f.name] ?? ""}
                    onChange={(e) => set(f.name, e.target.value)}
                  >
                    <option value="">{list.length ? "—" : "Faites d'abord les choix au-dessus"}</option>
                    {list.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id={id}
                    name={f.name}
                    type={f.type === "date" ? "date" : "text"}
                    required={f.required}
                    className="input"
                    value={values[f.name] ?? ""}
                    onChange={(e) => set(f.name, e.target.value)}
                  />
                )}
              </label>
            );
          })}
          {shop.max_quantity > 1 && (
            <label htmlFor="quantity" className="flex flex-col gap-1 text-sm">
              <span className="font-medium">Nombre</span>
              <input
                id="quantity"
                name="quantity"
                type="number"
                min={1}
                max={Math.min(shop.max_quantity, item.left ?? shop.max_quantity)}
                defaultValue={1}
                className="input w-28"
              />
            </label>
          )}
          <fieldset className="flex flex-col gap-2 border-t border-line pt-3">
            <legend className="text-sm font-medium">Vos coordonnées</legend>
            <input
              name="name"
              required
              placeholder="Nom complet"
              autoComplete="name"
              className="input"
              aria-label="Nom complet"
            />
            <input
              name="phone"
              type="tel"
              placeholder="Téléphone"
              autoComplete="tel"
              className="input"
              aria-label="Téléphone"
            />
            <input
              name="email"
              type="email"
              placeholder="Adresse électronique (facultatif)"
              autoComplete="email"
              className="input"
              aria-label="Adresse électronique"
            />
          </fieldset>
          <button type="submit" className="btn-primary" disabled={busy || item.left === 0}>
            Continuer
          </button>
        </form>
      )}
    </div>
  );
}
