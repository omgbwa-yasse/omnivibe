import type { Metadata } from "next";
import { LayoutGrid } from "lucide-react";

import { getT } from "@/i18n/server";

import { LoginForm } from "./login-form";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: t("auth.title") };
}

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  const { t } = await getT();
  return (
    <div className="grid min-h-[calc(100dvh-3rem)] place-items-center p-4">
      <div className="card w-full max-w-sm p-6">
        <div className="mb-6 flex items-center gap-2">
          <LayoutGrid className="size-6 text-brand" aria-hidden />
          <h1 className="text-xl font-medium">{t("auth.title")}</h1>
        </div>
        <p className="mb-4 text-sm text-muted">{t("auth.intro")}</p>
        <LoginForm next={next} />
      </div>
    </div>
  );
}
