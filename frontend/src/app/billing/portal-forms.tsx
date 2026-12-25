"use client";

import { useActionState, useState } from "react";
import { CreditCard, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { BillingPortal } from "@/lib/api";

import { payInvoice, saveAccount, subscriptionAction, type PayState } from "./actions";

export function AccountForm({ account }: { account: BillingPortal["account"] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveAccount, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <Field
        name="legal_name"
        label={t("billing.legalName")}
        required
        defaultValue={account?.legal_name}
        error={err("legal_name")}
      />
      <Field
        name="email"
        label={t("billing.email")}
        type="email"
        required
        defaultValue={account?.email}
        error={err("email")}
      />
      <Field
        name="country"
        label={t("billing.country")}
        maxLength={2}
        required
        defaultValue={account?.country ?? "CM"}
        error={err("country")}
      />
      <Field
        name="currency"
        label={t("billing.currency")}
        maxLength={3}
        required
        defaultValue={account?.currency ?? "XAF"}
        error={err("currency")}
      />
      <Field name="tax_id" label={t("billing.taxId")} defaultValue={account?.tax_id} />
      <Field name="address" label={t("billing.address")} defaultValue={account?.address} />
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}

export function SubscribeForm({ portal }: { portal: BillingPortal }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(subscriptionAction, {});
  const sub = portal.subscription;
  const plans = (portal.plans ?? []).filter((p) => !p.on_quote);
  const { locale } = useT();
  const currency = portal.account?.currency ?? "EUR";
  // Tesler: the system does the multiplication; the user sees what they commit to before paying.
  const [pick, setPick] = useState({
    plan: sub?.plan ?? plans[0]?.code ?? "",
    period: "month",
    seats: sub?.seats ?? 1,
  });
  const plan = plans.find((p) => p.code === pick.plan);
  const period = sub ? "month" : pick.period;
  const unit = Number(plan?.prices[period] ?? (period === "year" ? Number(plan?.prices.month ?? 0) * 12 : 0));
  const total = unit * Math.max(1, pick.seats);
  const totalText = new Intl.NumberFormat(locale, { style: "currency", currency }).format(total);
  const per = t(period === "year" ? "billing.perYear" : "billing.perMonth");
  return (
    <ActionForm
      action={action}
      state={state}
      className="flex flex-wrap items-end gap-2"
      noValidate
      onChange={(e) => {
        const d = new FormData(e.currentTarget);
        setPick({
          plan: String(d.get("plan") ?? pick.plan),
          period: String(d.get("period") ?? pick.period),
          seats: Number(d.get("seats")) || 1,
        });
      }}
      onSubmitCapture={(e) => {
        const ask = t("billing.confirmSubscription", {
          plan: plan?.name ?? pick.plan,
          seats: pick.seats,
          total: `${totalText} ${per}`,
        });
        if (!window.confirm(ask)) e.preventDefault();
      }}
    >
      <div className="basis-full">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="action" value={sub ? "change" : "subscribe"} />
      <Select
        name="plan"
        label={t("billing.plan")}
        defaultValue={sub?.plan ?? plans[0]?.code}
        options={plans.map((p) => ({
          value: p.code,
          label: `${p.name} — ${p.prices.month ?? "?"} ${portal.account?.currency} / ${t("billing.userMonth")}`,
        }))}
      />
      {!sub && (
        <Select
          name="period"
          label={t("billing.period")}
          options={[
            { value: "month", label: t("billing.monthly") },
            { value: "year", label: t("billing.yearly") },
          ]}
        />
      )}
      <Field
        name="seats"
        label={t("billing.seats")}
        type="number"
        min={1}
        defaultValue={sub?.seats ?? 1}
        className="w-28"
      />
      {!sub && <Field name="coupon" label={t("billing.coupon")} className="w-36" />}
      {total > 0 && (
        <p className="self-center text-sm" aria-live="polite">
          {t("billing.estimatedTotal")} : <strong className="tabular-nums">{totalText}</strong> {per}
        </p>
      )}
      <button type="submit" className="btn-primary" disabled={pending}>
        {sub ? t("billing.change") : t("billing.subscribe")}
      </button>
    </ActionForm>
  );
}

export function PayForm({
  invoiceId,
  gateways,
}: {
  invoiceId: string;
  gateways: NonNullable<BillingPortal["gateways"]>;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<PayState, FormData>(payInvoice, {});
  if (gateways.length === 0) return <span className="text-sm text-muted">{t("billing.noGateway")}</span>;
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="invoice" value={invoiceId} />
      <label className="sr-only" htmlFor={`gw-${invoiceId}`}>
        {t("billing.method")}
      </label>
      <select id={`gw-${invoiceId}`} name="gateway" className="input h-8 py-0">
        {gateways.map((g) => (
          <option key={g.id} value={g.id}>
            {g.name}
          </option>
        ))}
      </select>
      <button type="submit" className="btn-primary h-8" disabled={pending}>
        <CreditCard className="size-4" aria-hidden /> {t("billing.pay")}
      </button>
      {state.error && <FormAlert state={state} />}
      {state.payment?.instructions && (
        <pre className="basis-full rounded-md border border-line bg-warning-subtle p-2 text-xs whitespace-pre-wrap">
          {state.payment.instructions}
        </pre>
      )}
    </form>
  );
}
