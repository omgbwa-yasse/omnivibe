import "server-only";

import { cookies } from "next/headers";

import { Api, ApiNotFoundError, createAdapter } from "./outlet";

/**
 * Data layer: outlet-orm API models over the Django REST API.
 *
 * Django stays the only process that touches the database, so permissions, entity
 * isolation and audit are enforced in one place (spec §13, §16). Server-only: the user's
 * token is read from an httpOnly cookie for every request and never reaches the browser.
 */
export const TOKEN_COOKIE = "omni_token";
export const API_URL = process.env.OMNI_API_URL ?? "http://127.0.0.1:8000/api/v1";

export const adapter = createAdapter({
  baseUrl: API_URL,
  timeout: 10_000,
  // The runtime reads `maxRetries`; the shipped RetryConfig type calls it `retries`.
  retry: { maxRetries: 1, delay: 300 } as unknown as { retries: number },
  // `dynamicHeaders` runs before each request, inside the request's async context.
  ...({
    dynamicHeaders: async () => {
      const jar = await cookies();
      const token = jar.get(TOKEN_COOKIE)?.value;
      // Django answers (validation messages) in the user's interface language.
      const lang = jar.get("omni_locale")?.value === "en" ? "en" : "fr";
      return { "Accept-Language": lang, ...(token ? { Authorization: `Token ${token}` } : {}) };
    },
  } as object),
});

// `queryStrategy` is read by ApiQueryBuilder but missing from ApiConfig in the shipped types.
const config = { adapter, queryStrategy: "django" } as Parameters<typeof Api.configure>[0];

export type ModuleRow = {
  id: string;
  name: string;
  number: number | null;
  label: string;
  kind: "core" | "module" | "addon" | "country_pack" | "compliance_pack";
  category: string;
  version: string;
  parent: string | null;
  status: string;
  requires: string[];
  depth: number;
  enabled?: boolean;
  /** Only with `?details=1`. */
  description?: string;
};

export type EntityRow = {
  id: number;
  name: string;
  organisation_id: number;
  organisation_name: string;
  country: string;
  currency: string;
  country_pack: string;
  enabled_modules: string[];
};

export type UnitRow = { id: number; entity_id: number; parent_id: number | null; name: string };

export type ContactAction = "update" | "archive" | "restore" | "merge";

export type ContactRow = {
  id: string;
  entity_id: number;
  kind: "person" | "company";
  name: string;
  company_id: string | null;
  company_name: string | null;
  job_title: string;
  email: string;
  phone: string;
  address: string;
  city: string;
  country: string;
  tags: string[];
  notes: string;
  state: "active" | "archived" | "merged";
  archived_at: string | null;
  merged_into_id: string | null;
  merged_into_name: string | null;
  masked: boolean;
  created_at: string;
  updated_at: string;
  allowed_actions?: ContactAction[];
};

export type MailStatus = "registered" | "assigned" | "in_progress" | "answered" | "closed" | "dismissed";
export type MailAction = "assign" | "set_due_date" | "start" | "answer" | "close" | "dismiss" | "update";

export type MailRow = {
  id: string;
  entity_id: number;
  number: string;
  direction: "in" | "out";
  date: string;
  correspondent_id: string;
  correspondent_name: string;
  subject: string;
  their_reference: string;
  channel: "post" | "email" | "hand" | "courier";
  priority: "normal" | "urgent";
  confidential: boolean;
  status: MailStatus;
  assigned_unit_id: number | null;
  assigned_unit_name: string | null;
  due_on: string | null;
  in_reply_to_id: string | null;
  in_reply_to_number: string | null;
  reply_id: string | null;
  reply_number: string | null;
  summary: string;
  has_digital_copy?: boolean;
  dismissal_reason: string;
  closed_at: string | null;
  overdue: boolean;
  masked: boolean;
  created_at: string;
  updated_at: string;
  allowed_actions?: MailAction[];
};

export type TaskStatus = "todo" | "in_progress" | "done" | "cancelled";
export type TaskAction = "start" | "complete" | "cancel" | "reopen" | "assign" | "update" | "add_subtask";

export type TaskRow = {
  id: string;
  entity_id: number;
  title: string;
  description: string;
  status: TaskStatus;
  priority: "low" | "normal" | "high";
  due_on: string | null;
  assignee_id: number | null;
  assignee_name: string | null;
  unit_id: number | null;
  unit_name: string | null;
  parent_id: string | null;
  parent_title: string | null;
  source_type: string;
  source_id: string;
  source_label: string;
  cancel_reason: string;
  completed_at: string | null;
  overdue: boolean;
  subtasks_open: number;
  subtasks_total: number;
  created_by_name: string | null;
  created_at: string;
  allowed_actions?: TaskAction[];
};

export type Member = { id: number; name: string };

export type ProjectStatus = "draft" | "active" | "on_hold" | "closed" | "cancelled";
export type ProjectAction =
  | "activate"
  | "hold"
  | "resume"
  | "close"
  | "cancel"
  | "change"
  | "change_budget"
  | "record_expense"
  | "add_member"
  | "add_milestone";

export type ProjectRow = {
  id: string;
  entity_id: number;
  code: string;
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string;
  end_date: string;
  budget_amount: string | null;
  currency: string;
  spent: string | null;
  remaining: string | null;
  overrun: boolean | null;
  manager_id: number;
  manager_name: string | null;
  carrying_unit_id: number | null;
  carrying_unit_name: string | null;
  progress: number;
  task_total: number;
  task_done: number;
  tasks_open: number;
  milestones_total: number;
  milestones_reached: number;
  hold_reason: string;
  closed_at: string | null;
  cancel_reason: string;
  cancelled_at: string | null;
  created_by_name: string | null;
  created_at: string;
  updated_at: string;
  allowed_actions?: ProjectAction[];
};

export type ProjectMilestoneRow = {
  id: string;
  project_id: string;
  name: string;
  due_date: string;
  status: "pending" | "reached" | "missed";
  order: number;
  reached_at: string | null;
  late: boolean;
  allowed_actions?: string[];
};

export type ProjectMemberRow = {
  user_id: number;
  name: string | null;
  role: "manager" | "member" | "observer";
  joined_at: string;
};

export type ProjectBudgetEntryRow = {
  id: number;
  incurred_on: string;
  label: string;
  amount: string;
  category: string;
  entered_by_name: string | null;
  created_at: string;
};

export type ProjectTaskLinkRow = {
  id: number;
  task_id: string;
  task_title: string;
  task_status: TaskStatus;
  task_due_on: string | null;
  task_assignee_name: string | null;
  milestone_id: string | null;
  milestone_name: string | null;
  linked_at: string;
};

export type FinalAction = "destroy" | "keep" | "review";

/** A rule of the retention schedule (kept apart from the filing plan). */
export type RetentionRuleRow = {
  id: number;
  entity_id: number;
  code: string;
  title: string;
  retention_years: number;
  final_action: FinalAction;
  legal_reference: string;
  legal_text: string;
  notes: string;
  is_active: boolean;
  nodes_count: number;
};

export type FilingNodeRow = {
  id: number;
  entity_id: number;
  parent_id: number | null;
  code: string;
  title: string;
  /** Own rule (optional); `rule` is the one that applies, own or inherited from a parent. */
  retention_rule_id: number | null;
  rule: Pick<RetentionRuleRow, "id" | "code" | "title" | "retention_years" | "final_action" | "legal_reference"> | null;
  inherited_rule: boolean;
  /** @deprecated read `rule` */
  final_action?: "" | FinalAction;
  is_active: boolean;
  has_rule: boolean;
  documents_count: number;
};

export type Checklist = {
  filing_plan: boolean;
  retention_rules: boolean;
  storage_space: boolean;
  /** null: no antivirus add-on installed (the item is hidden). */
  antivirus: boolean | null;
  storage_provider: string;
  storage_error: string;
  complete: boolean;
};

export type StorageField = { name: string; secret: boolean; required: boolean; kind: string; default: string };

export type StorageProviderInfo = { name: string; label: string; fields: StorageField[] };

/** A provider's settings for one entity. Secrets are write-only: only their names are returned. */
export type StorageConfigRow = {
  provider: string;
  options: Record<string, string>;
  secrets_set: string[];
  is_active: boolean;
  last_check_ok: boolean;
  last_error: string;
  last_check_at: string | null;
};

export type StorageState = { providers: StorageProviderInfo[]; configs: StorageConfigRow[]; active: string };

export type DocumentStatus = "active" | "closed" | "destroyed" | "kept";
export type DocumentAction = "download" | "update" | "add_version" | "close" | "destroy" | "keep";

export type VersionRow = {
  number: number;
  filename: string;
  mime_type: string;
  size: number;
  sha256: string;
  uploaded_at: string;
  uploaded_by_name: string | null;
  available: boolean;
};

export type DocumentRow = {
  id: string;
  producer_id?: number | null;
  producer_name?: string | null;
  folder_id?: string | null;
  folder_title?: string | null;
  type_id?: number | null;
  type_name?: string | null;
  metadata?: Record<string, unknown>;
  fields_info?: import("@/app/archives/metadata-inputs").MetaField[];
  entity_id: number;
  title: string;
  node_id: number;
  node_code: string;
  node_title: string;
  final_action: FilingNodeRow["final_action"];
  document_date: string | null;
  confidential: boolean;
  status: DocumentStatus;
  closed_at: string | null;
  disposal_due_on: string | null;
  disposed_at: string | null;
  disposal_reason: string;
  source_type: string;
  source_id: string;
  source_label: string;
  versions: VersionRow[];
  masked: boolean;
  allowed_actions: DocumentAction[];
  created_by_name: string | null;
  created_at: string;
};

export type HistoryRow = { at: string; action: string; actor: string | null; details: Record<string, unknown> };

export type Me = {
  id: number;
  username: string;
  name: string;
  is_superuser: boolean;
  entity_ids: number[];
  two_factor?: boolean;
  two_factor_setup_required?: boolean;
};

// No `fillable` on any model: outlet-orm also applies it when hydrating server responses,
// which would drop read-only fields. Django validates every write.
export class Module extends Api<ModuleRow> {
  static endpoint = "/modules";
}
Module.configure(config);
export class Entity extends Api<EntityRow> {
  static endpoint = "/entities";
}
Entity.configure(config);
export class Unit extends Api<UnitRow> {
  static endpoint = "/units";
}
Unit.configure(config);
export class Contact extends Api<ContactRow> {
  static endpoint = "/contacts";
}
Contact.configure(config);
export class Task extends Api<TaskRow> {
  static endpoint = "/tasks";
}
Task.configure(config);
export class Document extends Api<DocumentRow> {
  static endpoint = "/archives/documents";
}
Document.configure(config);
export class Mail extends Api<MailRow> {
  static endpoint = "/correspondence/mails";
}
Mail.configure(config);
export class Project extends Api<ProjectRow> {
  static endpoint = "/projects/projects";
}
Project.configure(config);

export type Page<T> = { rows: T[]; total: number; page: number; perPage: number; pages: number };
type RawPaginator = { data: unknown[]; total: number };

/**
 * outlet-orm's JS signature is `paginate(page, perPage)`; the shipped .d.ts declares
 * `(perPage, page)`. Returns plain objects, which Server Components can pass to Client Components.
 */
export async function paginate<T>(
  query: { paginate: (...args: number[]) => Promise<unknown> },
  page: number,
  perPage = 20,
): Promise<Page<T>> {
  const p = (await query.paginate(page, perPage)) as RawPaginator;
  const total = p.total ?? 0;
  return { rows: p.data as T[], total, page, perPage, pages: Math.max(1, Math.ceil(total / perPage)) };
}

type AnyModel = { find: (id: number | string) => Promise<{ toJSON(): Record<string, unknown> } | null> };

/** `find` that returns a plain object, or null on 404. */
export async function findRow<T>(model: AnyModel, id: number | string): Promise<T | null> {
  try {
    const row = await model.find(id);
    return row ? (row.toJSON() as T) : null;
  } catch (err) {
    if (err instanceof ApiNotFoundError) return null;
    throw err;
  }
}

/** Every row of a small list (units, contacts for a select), up to `max`. */
export async function allRows<T>(
  query: { limit(n: number): { get(): Promise<{ toJSON(): unknown }[]> } },
  max = 200,
): Promise<T[]> {
  const rows = await query.limit(max).get();
  return rows.map((r) => r.toJSON() as T);
}

/** Raw call for endpoints that are not CRUD (transition actions, history, auth). */
export async function request<T>(
  method: "GET" | "POST" | "PATCH" | "PUT" | "DELETE",
  path: string,
  body?: unknown,
): Promise<T> {
  return (await adapter.request(method, path, body === undefined ? undefined : ({ body } as object))) as T;
}

/** A transition of docs/05-etats.md: POST /correspondence/mails/{id}/{action}. */
export function mailAction(
  id: string,
  action: "assign" | "due-date" | "start" | "answer" | "close" | "dismiss",
  body: Record<string, unknown> = {},
): Promise<MailRow> {
  return request<MailRow>("POST", `/correspondence/mails/${encodeURIComponent(id)}/${action}`, body);
}

/** A transition of modules/contacts/docs/05-etats.md: POST /contacts/{id}/{action}. */
export function contactAction(id: string, action: "archive" | "restore" | "merge", body: Record<string, unknown> = {}) {
  return request<ContactRow>("POST", `/contacts/${encodeURIComponent(id)}/${action}`, body);
}

export function contactHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/contacts/${encodeURIComponent(id)}/history`);
}

/** A transition of modules/tasks/docs/05-etats.md: POST /tasks/{id}/{action}. */
export function taskAction(
  id: string,
  action: "start" | "complete" | "cancel" | "reopen" | "assign",
  body: Record<string, unknown> = {},
) {
  return request<TaskRow>("POST", `/tasks/${encodeURIComponent(id)}/${action}`, body);
}

export function taskHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/tasks/${encodeURIComponent(id)}/history`);
}

export function entityMembers(entityId: number): Promise<Member[]> {
  return request<Member[]>("GET", `/tasks/assignees?entity=${entityId}`);
}

// ── Projects (module 13) ────────────────────────────────────────────────────────────────
export type ProjectList = { data: ProjectRow[]; total: number };

export function listProjects(params: Record<string, string | number | undefined>): Promise<ProjectList> {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") q.set(key, String(value));
  }
  return request<ProjectList>("GET", `/projects/projects?${q}`);
}

export function projectDetail(id: string): Promise<ProjectRow> {
  return request<ProjectRow>("GET", `/projects/projects/${encodeURIComponent(id)}`);
}

export function projectMembers(id: string): Promise<ProjectMemberRow[]> {
  return request<ProjectMemberRow[]>("GET", `/projects/projects/${encodeURIComponent(id)}/members`);
}

export function projectMilestones(id: string): Promise<ProjectMilestoneRow[]> {
  return request<ProjectMilestoneRow[]>("GET", `/projects/projects/${encodeURIComponent(id)}/milestones`);
}

export function projectTasks(id: string): Promise<ProjectTaskLinkRow[]> {
  return request<ProjectTaskLinkRow[]>("GET", `/projects/projects/${encodeURIComponent(id)}/tasks`);
}

export function projectExpenses(id: string): Promise<ProjectBudgetEntryRow[]> {
  return request<ProjectBudgetEntryRow[]>("GET", `/projects/projects/${encodeURIComponent(id)}/expenses`);
}

export function projectHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/projects/projects/${encodeURIComponent(id)}/history`);
}

/** A transition of modules/projects/docs/03-etats.md: POST /projects/projects/{id}/{action}. */
export function projectAction(
  id: string,
  action: "activate" | "hold" | "resume" | "close" | "cancel",
  body: Record<string, unknown> = {},
): Promise<ProjectRow> {
  return request<ProjectRow>("POST", `/projects/projects/${encodeURIComponent(id)}/${action}`, body);
}

/** A06 — mark a milestone reached or missed. */
export function milestoneAction(id: string, status: "reached" | "missed"): Promise<ProjectMilestoneRow> {
  return request<ProjectMilestoneRow>("POST", `/projects/milestones/${encodeURIComponent(id)}/mark`, { status });
}

// ── Archives (module 14) ──────────────────────────────────────────────────────────────────
export function retentionSchedule(entityId: number, activeOnly = false): Promise<RetentionRuleRow[]> {
  return request<RetentionRuleRow[]>(
    "GET",
    `/archives/retention-rules?entity=${entityId}${activeOnly ? "&active=true" : ""}`,
  );
}

export function filingPlan(entityId: number, activeOnly = false): Promise<FilingNodeRow[]> {
  return request<FilingNodeRow[]>("GET", `/archives/plan?entity=${entityId}${activeOnly ? "&active=true" : ""}`);
}

export function archivesChecklist(entityId: number): Promise<Checklist> {
  return request<Checklist>("GET", `/archives/plan/checklist?entity=${entityId}`);
}

export function archivesPermissions(
  entityId: number,
): Promise<{ manage_plan: boolean; add_document: boolean; manage_storage: boolean; dispose: boolean }> {
  return request("GET", `/archives/plan/permissions?entity=${entityId}`);
}

/** Installed storage providers (with their fields) and the entity's configurations. */
export function archivesStorage(entityId: number): Promise<StorageState> {
  return request<StorageState>("GET", `/archives/storage?entity=${entityId}`);
}

/** Save a provider's settings and activate it when the connection test passes. */
export function saveStorage(body: {
  entity_id: number;
  provider: string;
  options: Record<string, string>;
  secrets: Record<string, string>;
}): Promise<StorageConfigRow> {
  return request<StorageConfigRow>("POST", "/archives/storage", body);
}

/** Re-test the active provider (or the local disk when none is configured). */
export function testStorage(
  entityId: number,
): Promise<StorageConfigRow | { provider: string; last_check_ok: boolean; last_error: string }> {
  return request("POST", `/archives/storage/test?entity=${entityId}`);
}

/** New files go back to the local disk; older files stay where they are. */
export function setLocalStorage(entityId: number): Promise<{ active: string }> {
  return request("POST", `/archives/storage/use-local?entity=${entityId}`);
}

/** Relay URL of the signed disposal list (PDF) of the documents due for destruction. */
export function disposalListUrl(entityId: number): string {
  return `/archives/disposal-list?entity=${entityId}`;
}

export function documentAction(
  id: string,
  action: "close" | "destroy_files" | "keep",
  body: Record<string, unknown> = {},
) {
  return request<DocumentRow>("POST", `/archives/documents/${encodeURIComponent(id)}/${action}`, body);
}

export function documentHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/archives/documents/${encodeURIComponent(id)}/history`);
}

/** Headers of the signed-in user, for calls made with fetch (multipart uploads, downloads). */
export async function authHeaders(): Promise<Record<string, string>> {
  const jar = await cookies();
  const token = jar.get(TOKEN_COOKIE)?.value;
  const lang = jar.get("omni_locale")?.value === "en" ? "en" : "fr";
  return { "Accept-Language": lang, ...(token ? { Authorization: `Token ${token}` } : {}) };
}

/**
 * Multipart POST (files). The adapter sends JSON only, so uploads use fetch; errors are turned
 * into the same outlet-orm error classes so forms handle them like any other call.
 */
export async function upload<T>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "POST",
    body: form,
    headers: await authHeaders(),
    cache: "no-store",
  });
  const body = await res.json().catch(() => ({}));
  if (res.ok) return body as T;
  const { ApiValidationError, ApiForbiddenError, ApiUnauthorizedError, ApiResponseError } = await import("./outlet");
  if (res.status === 422)
    throw new ApiValidationError(body.message, {
      statusCode: 422,
      source: "server",
      errors: body.errors ?? {},
    } as never);
  if (res.status === 403) throw new ApiForbiddenError(body.message);
  if (res.status === 401) throw new ApiUnauthorizedError(body.message);
  throw new ApiResponseError(body.message, res.status);
}

export type MailDocuments = { configured: boolean; documents: DocumentRow[] };

export function mailDocuments(mailId: string): Promise<MailDocuments> {
  return request<MailDocuments>("GET", `/correspondence/mails/${encodeURIComponent(mailId)}/documents`);
}

export function mailHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/correspondence/mails/${encodeURIComponent(id)}/history`);
}

export async function listModules(): Promise<ModuleRow[]> {
  return (await Module.all()).map((m) => m.toJSON() as ModuleRow);
}

export function getEntity(id: number) {
  return findRow<EntityRow>(Entity, id);
}

export { Api };

// ── Module configuration (core engine, omni-module-builder §3) ────────────────────────────
export type ConfigSetting = {
  key: string;
  code: string;
  type: string;
  section: string;
  label: string;
  help: string;
  default: unknown;
  value: unknown;
  source: "default" | "organisation" | "entity" | "unit" | "user";
  imposed: boolean;
  overridden: boolean;
  choices: string[];
  min: number | null;
  max: number | null;
  editable: boolean;
  locked: boolean;
};
export type ConfigCheck = { code: string; ok: boolean; blocking: boolean; label: string; message: string; fix: string };
export type ConfigStatus = { complete: boolean; checks: ConfigCheck[] };
export type ConfigSequence = { name: string; setting: string; pattern: string; reset: string; next: string };
export type ImportLine = { module: string; key: string; ok: boolean; error: string };

export function configSettings(module: string, entityId: number): Promise<ConfigSetting[]> {
  return request<ConfigSetting[]>("GET", `/config/${encodeURIComponent(module)}/settings?entity=${entityId}`);
}

export function saveConfigSetting(
  module: string,
  body: { entity_id: number; key: string; value?: unknown; reset?: boolean },
) {
  return request<ConfigSetting>("POST", `/config/${encodeURIComponent(module)}/settings`, body);
}

export function configStatus(module: string, entityId: number): Promise<ConfigStatus> {
  return request<ConfigStatus>("GET", `/config/${encodeURIComponent(module)}/status?entity=${entityId}`);
}

export function configSequences(module: string, entityId: number): Promise<ConfigSequence[]> {
  return request<ConfigSequence[]>("GET", `/config/${encodeURIComponent(module)}/sequences?entity=${entityId}`);
}

/** YAML import (§3.9): the adapter sends JSON only, so the file goes through fetch. */
export async function importConfig(entityId: number, yaml: string, dryRun: boolean) {
  const res = await fetch(`${API_URL}/config/import?entity=${entityId}${dryRun ? "&dry_run=1" : ""}`, {
    method: "POST",
    body: yaml,
    headers: { ...(await authHeaders()), "Content-Type": "application/yaml" },
    cache: "no-store",
  });
  const body = await res.json().catch(() => ({}));
  if (res.ok) return body as { dry_run: boolean; applied: boolean; lines: ImportLine[] };
  const { ApiValidationError, ApiForbiddenError, ApiResponseError } = await import("./outlet");
  if (res.status === 422)
    throw new ApiValidationError(body.message, {
      statusCode: 422,
      source: "server",
      errors: body.errors ?? {},
    } as never);
  if (res.status === 403) throw new ApiForbiddenError(body.message);
  throw new ApiResponseError(body.message, res.status);
}

// ── Calendar (module 10) ────────────────────────────────────────────────────────────────────
export type CalendarRow = {
  id: string;
  entity_id: number;
  kind: "personal" | "unit" | "entity";
  name: string;
  color: string;
  visibility: "members" | "entity";
  is_active: boolean;
  owner_user_id: number | null;
  owner_unit_id: number | null;
  owner_name: string;
  can_write: boolean;
};
export type EventStatus = "tentative" | "confirmed" | "cancelled";
export type EventResponse = "invited" | "accepted" | "declined" | "tentative";
export type EventRow = {
  id: string;
  entity_id: number;
  calendar_id: string;
  calendar_name: string;
  color: string;
  title: string;
  location: string;
  category_id: number | null;
  start: string; // ISO in the entity's zone (wall time = characters 0–15)
  end: string;
  all_day: boolean;
  status: EventStatus;
  visibility: "public" | "private";
  organizer_id: number;
  masked: boolean;
  my_response: EventResponse | null;
};
export type EventParticipantRow = {
  id: number;
  user_id: number | null;
  name: string;
  external_email: string;
  response: EventResponse;
  comment: string;
  answered_at: string | null;
};
export type EventDetail = EventRow & {
  description: string;
  cancel_reason: string;
  cancelled_at: string | null;
  organizer_name: string;
  participants: EventParticipantRow[];
  allowed_actions: ("update" | "confirm" | "cancel" | "answer")[];
  my_reminders: number[];
  created_at: string;
  updated_at: string;
};
export type CategoryRow = { id: number; code: string; label: string; color: string; counts_as_busy: boolean };
export type CalendarContext = {
  rights: string[];
  categories: CategoryRow[];
  members: Member[];
  settings: {
    default_duration: number;
    reminders: number[];
    week_start: "monday" | "sunday" | "saturday";
    default_view: "day" | "week" | "month" | "list";
    default_visibility: "public" | "private";
    workday_start: string;
    workday_end: string;
    timezone: string;
    conflicts: "warn" | "block";
    ics: boolean;
  };
  due_reminders: { id: number; event_id: string; title: string; start: string; minutes_before: number }[];
};
export type ConflictRow = {
  user_id: number;
  user: string;
  event_id: string;
  title: string;
  start: string;
  end: string;
};

export function calendarContext(entityId: number): Promise<CalendarContext> {
  return request<CalendarContext>("GET", `/calendar/calendars/context?entity=${entityId}`);
}

export function listCalendars(entityId: number, all = false): Promise<CalendarRow[]> {
  return request<CalendarRow[]>("GET", `/calendar/calendars?entity=${entityId}${all ? "&all=true" : ""}`);
}

export function listEvents(entityId: number, params: Record<string, string>): Promise<EventRow[]> {
  const q = new URLSearchParams({ entity: String(entityId), ...params });
  return request<EventRow[]>("GET", `/calendar/events?${q}`);
}

export function getEvent(id: string): Promise<EventDetail> {
  return request<EventDetail>("GET", `/calendar/events/${encodeURIComponent(id)}`);
}

export function eventHistory(id: string): Promise<HistoryRow[]> {
  return request<HistoryRow[]>("GET", `/calendar/events/${encodeURIComponent(id)}/history`);
}

export function eventAction(id: string, action: "confirm" | "cancel" | "answer" | "reminders", body: object = {}) {
  return request<EventDetail>("POST", `/calendar/events/${encodeURIComponent(id)}/${action}`, body);
}

export function calendarReports(entityId: number, start: string, end: string) {
  return request<{
    activity: { calendar: string; events: number; hours: number; cancelled: number; cancel_rate: number }[];
    answers: {
      sent: number;
      answered: number;
      accepted: number;
      answer_rate: number;
      accept_rate: number;
      avg_answer_hours: number | null;
    };
  }>("GET", `/calendar/reports?entity=${entityId}&start=${start}&end=${end}`);
}

/* ---- Module 5 Notifications ---- */

export type NotificationRow = {
  id: number;
  entity_id: number;
  kind: string;
  event: string;
  title: string;
  params: Record<string, string>;
  link: string;
  created_at: string;
  read_at: string | null;
};

export async function notificationsList(unread = false): Promise<NotificationRow[]> {
  const page = await request<{ data: NotificationRow[] }>(
    "GET",
    `/notifications?limit=100${unread ? "&unread=true" : ""}`,
  );
  return page.data;
}

export async function unreadNotifications(): Promise<number> {
  return (await request<{ count: number }>("GET", "/notifications/unread-count")).count;
}

/* ---- Module 121 Document engine ---- */

export type LetterheadRow = { title: string; lines: string; footer: string; can_edit: boolean };

export type TemplateRow = {
  code: string;
  module: string;
  name: string;
  subject: string;
  body: string;
  customised: boolean;
  fields: Record<string, string>;
  default_subject: string;
  default_body: string;
};

export function letterhead(entityId: number): Promise<LetterheadRow> {
  return request<LetterheadRow>("GET", `/documents/letterhead?entity=${entityId}`);
}

export function documentTemplates(entityId: number): Promise<{ templates: TemplateRow[]; can_edit: boolean }> {
  return request("GET", `/documents/templates?entity=${entityId}`);
}

/* ---- Module 122 Global search ---- */

export type SearchHit = { module: string; type: string; id: string; title: string; subtitle: string; link: string };

export function globalSearch(
  q: string,
  module?: string,
): Promise<{ query: string; modules: string[]; results: Record<string, SearchHit[]> }> {
  const params = new URLSearchParams({ q, limit: module ? "50" : "5" });
  if (module) params.set("module", module);
  return request("GET", `/search?${params}`);
}

/* ---- Module 123 Import ---- */

export type ImportField = { name: string; label: string; required: boolean; help: string };
export type ImporterRow = {
  code: string;
  module: string;
  label: string;
  help: string;
  fields: ImportField[];
  example: Record<string, string>[];
};
export type ImportError = { row: number; messages: string[] };
export type ImportJobRow = {
  id: number;
  importer: string;
  file_name: string;
  status: "draft" | "done";
  headers: string[];
  preview: string[][];
  total: number;
  mapping: Record<string, number>;
  created: number;
  failed: number;
  errors: ImportError[];
  created_at: string;
  finished_at: string | null;
  created_by: string;
  label?: string;
  help?: string;
  fields?: ImportField[];
};
export type ImportResult = {
  total: number;
  created: number;
  failed: number;
  errors: ImportError[];
  sample: string[];
  dry_run: boolean;
};

export function importers(entityId: number): Promise<ImporterRow[]> {
  return request("GET", `/imports/importers?entity=${entityId}`);
}

export function importJobs(entityId: number): Promise<ImportJobRow[]> {
  return request("GET", `/imports/jobs?entity=${entityId}`);
}

export function importJob(id: string): Promise<ImportJobRow> {
  return request("GET", `/imports/${encodeURIComponent(id)}`);
}

/* ---- Module 120 Products and services ---- */

export type RefRow = { id: number; code: string; label: string };
export type ReferenceRow = RefRow & { labels: Record<string, string>; is_active: boolean; in_use: boolean };
export type ProductAction = "update" | "archive" | "restore";
export type ProductRow = {
  id: string;
  entity_id: number;
  kind: "product" | "service";
  code: string;
  name: string;
  description: string;
  category: RefRow | null;
  unit: RefRow;
  sale_price: string;
  purchase_price: string | null;
  currency: string;
  barcode: string;
  is_active: boolean;
  archived_at: string | null;
  allowed_actions: ProductAction[];
};

const PRODUCTS_PER_PAGE = 50;

export async function productsPage(
  entityId: number,
  params: { q?: string; kind?: string; category?: string; state?: string },
  page: number,
): Promise<Page<ProductRow>> {
  const qs = new URLSearchParams({ entity: String(entityId), limit: String(PRODUCTS_PER_PAGE) });
  qs.set("offset", String((page - 1) * PRODUCTS_PER_PAGE));
  for (const [k, v] of Object.entries(params)) if (v) qs.set(k, v);
  const res = await request<{ data: ProductRow[]; total: number }>("GET", `/products/items?${qs}`);
  return {
    rows: res.data,
    total: res.total,
    page,
    perPage: PRODUCTS_PER_PAGE,
    pages: Math.max(1, Math.ceil(res.total / PRODUCTS_PER_PAGE)),
  };
}

export function product(id: string): Promise<ProductRow> {
  return request("GET", `/products/items/${encodeURIComponent(id)}`);
}

export function productHistory(id: string): Promise<HistoryRow[]> {
  return request("GET", `/products/items/${encodeURIComponent(id)}/history`);
}

export function productReferences(kind: "units" | "categories", entityId: number): Promise<ReferenceRow[]> {
  return request("GET", `/products/${kind}?entity=${entityId}`);
}

/* ---- Module 3: modules switched on per entity ---- */

export async function modulesFor(entityId: number, details = false): Promise<ModuleRow[]> {
  return (await request<{ data: ModuleRow[] }>("GET", `/modules?entity=${entityId}${details ? "&details=1" : ""}`))
    .data;
}

/* ---- Module 7: webhooks ---- */

export type DeliveryRow = {
  id: string;
  event: string;
  status: "pending" | "success" | "failed";
  attempts: number;
  response_code: number | null;
  error: string;
  created_at: string;
  delivered_at: string | null;
  next_attempt_at: string | null;
};
export type WebhookRow = {
  id: number;
  entity_id: number;
  name: string;
  url: string;
  events: string[];
  is_active: boolean;
  created_at: string;
  last_delivery: DeliveryRow | null;
};

export function webhooksList(entityId: number): Promise<WebhookRow[]> {
  return request("GET", `/webhooks?entity=${entityId}`);
}

export function webhookEvents(): Promise<{ event: string; module: string }[]> {
  return request("GET", "/webhooks/events");
}

export function webhookDeliveries(id: number): Promise<DeliveryRow[]> {
  return request("GET", `/webhooks/${id}/deliveries`);
}

/* ---- Module 8: AI assistant ---- */

export type AiMessage = { id: number; role: "user" | "assistant"; content: string; model: string | null };
export type AiPending = { id: number; tool: string; access: string; arguments: Record<string, unknown> };
export type AiConversation = {
  id: number;
  title: string;
  profile: string;
  updated_at: string;
  messages?: AiMessage[];
  pending?: AiPending[];
};
export type AiModelRow = {
  id: number;
  model_id: string;
  label: string;
  supports_tools: boolean;
  input_price: string;
  output_price: string;
  currency: string;
  is_active: boolean;
};
export type AiProviderRow = {
  id: number;
  name: string;
  driver: string;
  base_url: string;
  is_local: boolean;
  is_active: boolean;
  has_key: boolean;
  last_check_ok: boolean;
  last_check_at: string | null;
  last_error: string;
  models: AiModelRow[];
};
export type AiAdmin = {
  drivers: { code: string; label: string }[];
  providers: AiProviderRow[];
  profiles: {
    code: string;
    label: string;
    model_id: number | null;
    fallback_id: number | null;
    tools_enabled: boolean;
  }[];
  tools: { name: string; module: string; access: string; description: string }[];
};

export function aiConversations(entityId: number): Promise<AiConversation[]> {
  return request("GET", `/ai/conversations?entity=${entityId}`);
}

export function aiConversation(id: number): Promise<AiConversation> {
  return request("GET", `/ai/conversations/${id}`);
}

export function aiAdmin(entityId: number): Promise<AiAdmin> {
  return request("GET", `/ai/providers?entity=${entityId}`);
}

export function aiUsage(entityId: number): Promise<{
  calls: number;
  errors: number;
  by_model: {
    model__label: string;
    model__model_id: string;
    calls: number;
    input: number;
    output: number;
    cost: string;
    currency: string;
  }[];
}> {
  return request("GET", `/ai/usage?entity=${entityId}&days=30`);
}

/* ---- Module 124: Omni Cloud billing ---- */

export type BillingInvoice = {
  id: string;
  number: string;
  status: "open" | "paid" | "void";
  currency: string;
  total: string;
  subtotal: string;
  discount: string;
  tax: string;
  tax_rate: string;
  issued_on: string;
  due_on: string;
  period_start: string;
  period_end: string;
  dunning_level: number;
  lines: { description: string; quantity: string; unit_price: string; amount: string }[];
};
export type BillingPortal = {
  organisation: { id: number; name: string };
  account: {
    legal_name: string;
    country: string;
    currency: string;
    email: string;
    tax_id: string;
    address: string;
  } | null;
  subscription?: {
    id: number;
    plan: string;
    plan_name: string;
    status: string;
    seats: number;
    period: string;
    trial_ends_at: string | null;
    current_period_end: string;
    cancel_at_period_end: boolean;
  } | null;
  plans?: { code: string; name: string; on_quote: boolean; trial_days: number; prices: Record<string, string> }[];
  invoices?: BillingInvoice[];
  gateways?: { id: number; gateway: string; name: string }[];
};
export type BillingPayment = {
  id: string;
  status: string;
  amount: string;
  currency: string;
  gateway: string;
  checkout_url: string;
  instructions: string;
  error: string;
  invoice: string;
};

export function billingPortal(): Promise<BillingPortal> {
  return request("GET", "/billing/account");
}

export function billingOperator(): Promise<{
  accounts: {
    id: number;
    name: string;
    country: string;
    currency: string;
    subscription: { plan: string; status: string; seats: number } | null;
  }[];
  open_invoices: (BillingInvoice & { account: string })[];
}> {
  return request("GET", "/billing/operator/overview");
}

export function billingGateways(): Promise<{
  available: { code: string; label: string; credentials: string[] }[];
  accounts: {
    id: number;
    gateway: string;
    name: string;
    is_active: boolean;
    test_mode: boolean;
    countries: string[];
    currencies: string[];
    has_secrets: boolean;
  }[];
}> {
  return request("GET", "/billing/operator/gateways");
}

/* ---- Module 81: Omni Studio ---- */

export type StudioField = {
  id: number;
  code: string;
  label: string;
  type: string;
  required: boolean;
  choices: { code: string; label: string }[];
  target: string;
  formula: string;
  searchable: boolean;
  is_personal: boolean;
  show_in_list: boolean;
  is_archived: boolean;
};
export type StudioObject = {
  id: number;
  code: string;
  name: string;
  name_plural: string;
  extends: string;
  title_field: string;
  number_prefix: string;
  fields: StudioField[];
  rules: {
    id: number;
    name: string;
    trigger: string;
    condition: string;
    actions: Record<string, unknown>[];
    is_active: boolean;
  }[];
  can: string[];
};
export type StudioPackageRow = {
  id: number;
  code: string;
  name: string;
  version: string;
  license: string;
  status: string;
  fingerprint: string;
  notes: string;
  review_comment: string;
  installs: number;
  description?: string;
};
export type StudioModuleRow = {
  id: number;
  code: string;
  name: string;
  description: string;
  version: string;
  license: string;
  origin: "local" | "package";
  author: string;
  editable: boolean;
  objects?: StudioObject[];
  packages?: StudioPackageRow[];
};
export type StudioRecordRow = {
  id: number;
  number: string;
  title: string;
  data: Record<string, unknown>;
  parent_id: string;
};

export function studioModules(entityId: number): Promise<{
  can_design: boolean;
  native_objects: { path: string; label: string }[];
  modules: StudioModuleRow[];
}> {
  return request("GET", `/studio/modules?entity=${entityId}`);
}

export function studioModule(entityId: number, code: string): Promise<StudioModuleRow> {
  return request("GET", `/studio/modules/${encodeURIComponent(code)}?entity=${entityId}`);
}

export function studioRecords(
  entityId: number,
  code: string,
  obj: string,
): Promise<{ object: StudioObject; records: StudioRecordRow[] }> {
  return request(
    "GET",
    `/studio/modules/${encodeURIComponent(code)}/objects/${encodeURIComponent(obj)}/records?entity=${entityId}`,
  );
}

export function studioMarketplace(): Promise<{ published: StudioPackageRow[]; review?: StudioPackageRow[] }> {
  return request("GET", "/studio/marketplace");
}

// ── Add-on « Routing workflow » (116 → 16): mail types following a circuit ────────────────────
export interface MailCircuitRow {
  id: number;
  entity_id: number;
  code: string;
  name: string;
  direction: "" | "in" | "out";
  workflow_id: number;
  workflow: string;
  close_mail_when_done: boolean;
  is_active: boolean;
  steps: number;
}

export interface CircuitStep {
  key: string;
  name: string;
  office: string;
  due_days: number;
  state: "waiting" | "pending" | "approved" | "rejected" | "skipped" | string;
  due_on: string | null;
  late: boolean;
  days_late: number;
  decided_by: string | null;
  decided_at: string | null;
  comment: string;
}

export interface CircuitProgress {
  circuit: { id: number; name: string };
  instance_id: number;
  instance_number: string;
  status: string;
  due_on: string | null;
  late: boolean;
  current: CircuitStep | null;
  steps: CircuitStep[];
  started_at: string;
}

/** Mail types of the entity; [] when the add-on is not installed. */
export async function mailCircuits(entityId: number): Promise<MailCircuitRow[]> {
  try {
    return (await request<{ data: MailCircuitRow[] }>("GET", `/correspondence/circuits?entity=${entityId}`)).data;
  } catch {
    return [];
  }
}

/** Progress of a mail's circuit and the types it may still follow; null when the add-on is absent. */
export async function mailCircuit(
  id: string,
): Promise<{ progress: CircuitProgress | null; available: { id: number; name: string }[] } | null> {
  try {
    return await request("GET", `/correspondence/mails/${encodeURIComponent(id)}/circuit`);
  } catch {
    return null;
  }
}
