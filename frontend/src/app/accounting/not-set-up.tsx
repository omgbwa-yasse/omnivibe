import { SubmitForm } from "@/components/submit-form";
import { EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";

import { installAccounting } from "./actions";

/** Entity without a ledger: every accounting screen says so and offers the installation to the administrator. */
export async function NotSetUp({ entity, admin }: { entity: number; admin: boolean }) {
  const { t } = await getT();
  return (
    <div className="mx-auto max-w-[900px] p-4">
      <EmptyState
        title={t("accounting.notSetUp")}
        hint={t(admin ? "accounting.notSetUpHint" : "accounting.notSetUpAskAdmin")}
        action={
          admin ? (
            <SubmitForm action={installAccounting} label={t("accounting.install")} inline>
              <input type="hidden" name="entity_id" value={entity} />
            </SubmitForm>
          ) : undefined
        }
      />
    </div>
  );
}
