"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type AddonResult = { error?: string; ok?: string };

/** Only these add-on actions can be called from the wave 3 screens. */
const ALLOWED = [
  /^\/sales_stock\/issues\/\d+\/retry$/,
  /^\/purchases_stock\/orders$/,
  /^\/accounting_sales_purchases\/postings\/\d+\/retry$/,
  /^\/payroll_bank_transfer\/periods\/[0-9a-f-]{36}\/prepare$/,
  /^\/payroll_bank_transfer\/batches\/\d+\/execute$/,
  /^\/collections_sms\/messages\/\d+\/retry$/,
  /^\/microfinance_mobile_money\/loans\/\d+\/link$/,
  /^\/microfinance_mobile_money\/requests\/\d+\/retry$/,
  /^\/payments_links\/payments\/\d+\/send$/,
  /^\/projects_gantt\/links\/\d+\/schedule$/,
  /^\/projects_gantt\/dependencies$/,
  /^\/stock_barcode\/assign$/,
  /^\/hr_self_service\/requests$/,
  /^\/sales_pricelists\/lists$/,
  /^\/sales_pricelists\/lists\/\d+\/(items|customers)$/,
  /^\/sales_pricelists\/items\/\d+\/delete$/,
  /^\/purchases_tender\/tenders$/,
  /^\/purchases_tender\/tenders\/\d+\/(lines|suppliers|open|bids|award|cancel)$/,
  /^\/maintenance_stock\/parts\/[\w-]+\/link$/,
  /^\/maintenance_stock\/retry$/,
  /^\/fleet_maintenance\/services\/[\w-]+\/order$/,
  /^\/analytic_projects\/sync$/,
  /^\/tasks_calendar\/sync$/,
  /^\/tasks_recurring\/(rules|run)$/,
  /^\/tasks_recurring\/rules\/\d+\/toggle$/,
  /^\/payroll_payslip_email\/periods\/[\w-]+\/send$/,
  /^\/stock_valuation_accounting\/retry$/,
  /^\/projects_timesheet_billing\/projects\/[\w-]+\/(entries|settings|invoice)$/,
  /^\/projects_timesheet_billing\/entries\/\d+\/delete$/,
  /^\/subscriptions_dunning\/run$/,
  /^\/contracts_billing\/run$/,
  /^\/accounting_payroll\/periods\/[0-9a-f-]{36}\/post$/,
  /^\/hospital_appointments\/appointments\/[\w-]+\/check_in$/,
  /^\/hospital_insurance_billing\/claims$/,
  /^\/hospital_insurance_billing\/claims\/\d+\/(submit|settle)$/,
  /^\/archives_fulltext\/reindex$/,
  /^\/accounting_dsf_cm\/years\/[0-9a-f-]{36}\/(identity|freeze|file)$/,
  /^\/payroll_cm_declarations\/declarations\/[0-9a-f-]{36}\/(file|pay)$/,
  /^\/hr_self_service\/requests\/\d+\/decide$/,
  /^\/projects_gantt\/dependencies\/\d+\/delete$/,
  /^\/documents_sign_qualified\/requests\/[0-9a-f-]{36}\/(send|refresh|demo)$/,
  /^\/connectors\/[a-z_]+\/test$/,
  /^\/aml_sanctions_feed\/update$/,
  /^\/workflows_connectors\/(hooks|actions)(\/\d+\/(delete|test))?$/,
  /^\/treasury_bank_feeds\/accounts\/[0-9a-f-]{36}\/(link|unlink|fetch)$/,
  /^\/calendar_sync\/(sync|disconnect|demo|feed\/new)$/,
  /^\/freight_customs_edi\/declarations\/\d+\/(send|refresh)$/,
  /^\/hotel_channel_manager\/(sync|mapping|simulate)$/,
  /^\/laboratory_analyzers\/analyzers(\/\d+\/(token|paste|demo))?$/,
  /^\/travel_gds\/(search|book|orders\/\d+\/cancel)$/,
  /^\/real_estate_portals\/portals(\/\d+\/(token|simulate))?$/,
  /^\/recruitment_job_boards\/boards(\/\d+\/simulate)?$/,
  /^\/attendance_biometric\/(devices|badges|devices\/\d+\/simulate)$/,
  /^\/contracts_sign\/contracts\/\d+$/,
  /^\/correspondence_sign\/mails\/[0-9a-f-]{36}$/,
  /^\/fixed_assets_maintenance\/assets\/[0-9a-f-]{36}$/,
  /^\/ohs_maintenance\/hazards\/[0-9a-f-]{36}\/work-order$/,
  /^\/helpdesk_kb\/articles(\/\d+\/(delete|public))?$/,
  /^\/statistics_schedule\/schedules(\/\d+\/(send|delete|toggle))?$/,
  /^\/dashboards_share\/links\/\d+$/,
];

function message(err: unknown): string {
  const e = err as { message?: string; body?: { message?: string; errors?: Record<string, string[]> } };
  const errors = e?.body?.errors;
  if (errors) return Object.values(errors).flat().join(" ");
  return e?.body?.message ?? e?.message ?? "Erreur";
}

/** POST to an add-on endpoint; the form fields other than path, page and ok become the JSON body. */
export async function addonPost(_prev: AddonResult, form: FormData): Promise<AddonResult> {
  const path = String(form.get("path") ?? "");
  const page = String(form.get("page") ?? "/");
  if (!ALLOWED.some((r) => r.test(path))) return { error: "Action inconnue" };
  const body: Record<string, unknown> = {};
  for (const [k, v] of form.entries()) {
    if (["path", "page", "ok"].includes(k) || k.startsWith("$")) continue;
    const text = String(v);
    // digits become a number, except with a leading zero ("0699…" is a phone number, not 699…)
    body[k] = /^(0|[1-9]\d{0,14})$/.test(text) ? Number(text) : text;
  }
  try {
    await request("POST", path, body);
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath(page);
  return { ok: String(form.get("ok") ?? "Fait.") };
}
