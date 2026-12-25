"use client";

import { useEffect, useRef, useState } from "react";

import { useT } from "@/i18n/client";

const num = (v: FormDataEntryValue | null) =>
  Number(
    String(v ?? "")
      .replace(/\s/g, "")
      .replace(",", "."),
  ) || 0;

/**
 * Live debit / credit totals of the entry being typed (Tesler: the system does the sum, the user
 * sees the imbalance before saving, not after a refused submission).
 */
export function BalanceMeter({ lines }: { lines: number }) {
  const { t, locale } = useT();
  const ref = useRef<HTMLParagraphElement>(null);
  const [tot, setTot] = useState({ debit: 0, credit: 0 });
  useEffect(() => {
    const form = ref.current?.closest("form");
    if (!form) return;
    const update = () => {
      const data = new FormData(form);
      let debit = 0;
      let credit = 0;
      for (let i = 0; i < lines; i++) {
        debit += num(data.get(`debit_${i}`));
        credit += num(data.get(`credit_${i}`));
      }
      setTot({ debit, credit });
    };
    form.addEventListener("input", update);
    form.addEventListener("reset", () => setTimeout(update));
    return () => form.removeEventListener("input", update);
  }, [lines]);
  const fmt = (n: number) => new Intl.NumberFormat(locale, { minimumFractionDigits: 2 }).format(n);
  const gap = Math.round((tot.debit - tot.credit) * 100) / 100;
  return (
    <p ref={ref} className="flex flex-wrap gap-4 text-sm tabular-nums" aria-live="polite">
      <span>
        {t("accounting.debit")} : <strong>{fmt(tot.debit)}</strong>
      </span>
      <span>
        {t("accounting.credit")} : <strong>{fmt(tot.credit)}</strong>
      </span>
      <span className={gap === 0 ? "text-success-text" : "text-danger-text"}>
        {gap === 0 ? t("accounting.balanced") : `${t("accounting.gap")} : ${fmt(gap)}`}
      </span>
    </p>
  );
}
