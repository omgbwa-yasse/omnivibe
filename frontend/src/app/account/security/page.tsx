import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";

import { PolicyForm, type Policy } from "./policy-form";
import { TwoFactorPanel } from "./two-factor-panel";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("security.title") };
}

type Status = { enabled: boolean; recovery_left: number; confirmed_at: string | null };

/** Module 2 — the user's own two-factor authentication. */
export default async function SecurityPage() {
  const { t } = await getT();
  let status: Status;
  let policy: Policy;
  try {
    [status, policy] = await Promise.all([
      request<Status>("GET", "/auth/2fa"),
      request<Policy>("GET", "/auth/security-policy"),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("security.title") }]} />
      <div className="mx-auto grid max-w-[720px] gap-4 p-4">
        <TwoFactorPanel enabled={status.enabled} recoveryLeft={status.recovery_left} />
        {policy.can_edit && <PolicyForm policy={policy} />}
      </div>
    </>
  );
}
