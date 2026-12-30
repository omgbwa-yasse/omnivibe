import type { Metadata } from "next";

import { getT } from "@/i18n/server";

import { AccountingScreen, type SP } from "../screen";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("accounting.tabs.statements") };
}

export default async function Page({ searchParams }: { searchParams: Promise<SP> }) {
  return <AccountingScreen tab="statements" sp={await searchParams} />;
}
