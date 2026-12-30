import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getT } from "@/i18n/server";

import { AccountingScreen, type SP } from "./screen";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("accounting.title") };
}

const MOVED = ["new", "balance", "statements", "taxes", "settings"];

/** Entries. The former addresses (/accounting?tab=balance) lead to the screen's own address. */
export default async function AccountingPage({ searchParams }: { searchParams: Promise<SP & { tab?: string }> }) {
  const { tab, ...sp } = await searchParams;
  if (tab && MOVED.includes(tab)) {
    const query = new URLSearchParams(
      Object.entries(sp).filter((e): e is [string, string] => typeof e[1] === "string"),
    );
    redirect(`/accounting/${tab}${query.size ? `?${query}` : ""}`);
  }
  return <AccountingScreen tab="entries" sp={sp} />;
}
