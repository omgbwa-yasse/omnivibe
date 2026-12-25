import "server-only";

import type { Tone } from "./labels";
import { request } from "./api";

/** Module 34 Recrutement: types and reads (modules/recruitment/api). */

type Params = Record<string, string | number | undefined>;
const qs = (p: Params) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
};
const get = <T>(path: string, p: Params = {}) => request<T>("GET", `/recruitment/${path}?${qs(p)}`);

export const REQUISITION_TONE: Record<string, Tone> = {
  draft: "neutral",
  submitted: "info",
  hr_ok: "brand",
  approved: "success",
  rejected: "danger",
  cancelled: "neutral",
};
export const OPENING_TONE: Record<string, Tone> = {
  draft: "neutral",
  published: "success",
  paused: "warning",
  filled: "brand",
  cancelled: "danger",
};
export const APPLICATION_TONE: Record<string, Tone> = {
  open: "info",
  rejected: "danger",
  withdrawn: "neutral",
  transferred: "neutral",
  hired: "success",
};
export const OFFER_TONE: Record<string, Tone> = {
  draft: "neutral",
  pending_approval: "warning",
  approved: "brand",
  sent: "info",
  accepted: "success",
  declined: "danger",
  expired: "danger",
  withdrawn: "neutral",
};

export type Rights = {
  manage: boolean;
  request: boolean;
  approve_requisition: boolean;
  approve_offer: boolean;
  hire: boolean;
  report: boolean;
  reference: boolean;
  admin: boolean;
};
export type Ref = {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
  is_system: boolean;
  replacement?: boolean;
  side?: string;
  subject?: string;
  body?: string;
  description?: string;
  unit_cost?: string;
};
export type Criterion = { id: string; label: string; description: string; weight: number };
export type Lists = {
  reasons: Ref[];
  sources: Ref[];
  rejections: Ref[];
  templates: Ref[];
  pools: Ref[];
  pipelines: (Ref & { stages: { name: string; role: string }[] })[];
  scorecards: (Ref & { criteria: Criterion[] })[];
  jobs: { id: string; name: string }[];
  units: { id: number; name: string }[];
  people: { id: number; name: string }[];
  openings: { id: string; title: string; number: string }[];
};
export type Requisition = {
  id: string;
  number: string;
  status: string;
  status_label: string;
  job: string;
  unit: string;
  unit_id: number;
  headcount: number;
  reason: string;
  contract_kind: string;
  salary: string | null;
  currency: string;
  wanted_on: string | null;
  out_of_plan: boolean;
  justification: string;
  requested_by: string | null;
  requested_by_id: number | null;
  validated_by: string | null;
  decided_by: string | null;
  decision_note: string;
};
export type Stage = { id: string; name: string; role: string; order: number };
export type Application = {
  id: string;
  candidate_id: string;
  candidate: string;
  opening_id: string;
  opening: string;
  opening_number: string;
  stage_id: string;
  stage: string;
  stage_role: string;
  status: string;
  status_label: string;
  source: string | null;
  internal: boolean;
  rejection_reason: string | null;
  created_at: string;
  moved_at: string | null;
  employee_id: string | null;
};
export type Opening = {
  id: string;
  number: string;
  status: string;
  status_label: string;
  title: string;
  job: string;
  unit: string;
  requisition_id: string | null;
  contract_kind: string;
  location: string;
  description: string;
  profile: string;
  salary_shown: string;
  deadline: string | null;
  headcount: number;
  internal: boolean;
  recruiter: string | null;
  scorecard_id: string | null;
  panel: { id: number; name: string }[];
  open_applications?: number;
  hired?: number;
};
export type OpeningDetail = Opening & { stages: Stage[]; applications: Application[]; can_manage: boolean };
export type Message = { id: string; subject: string; body: string; status: string; created_at: string };
export type Candidate = {
  id: string;
  name: string;
  last_name: string;
  first_names: string;
  email: string;
  phone: string;
  city: string;
  tags: string[];
  internal: boolean;
  anonymized: boolean;
  last_activity_at: string | null;
  notes?: string;
  documents?: { id: string; kind: string; name: string; size: number; created_at: string }[];
  consents?: { scope: string; given_on: string; origin: string; months: number }[];
  applications?: Application[];
  pools?: string[];
  messages?: Message[];
};
export type Interview = {
  id: string;
  starts_at: string;
  minutes: number;
  mode: string;
  place: string;
  status: string;
  status_label: string;
  report: string;
  panel: string[];
};
export type Evaluation = {
  id: string;
  evaluator: string;
  evaluator_id: number;
  recommendation: string;
  comment: string;
  overall: string | null;
  submitted_at: string | null;
  scores: Record<string, number>;
};
export type Offer = {
  id: string;
  status: string;
  status_label: string;
  salary: string;
  currency: string;
  start_on: string;
  contract_type_code: string;
  ends_on: string | null;
  probation_months: number | null;
  benefits: string;
  respond_by: string;
  needs_approval: boolean;
  approved_by: string | null;
  created_by_id: number | null;
  note: string;
};
export type ApplicationDetail = Application & {
  can_manage: boolean;
  can_hire: boolean;
  can_approve_offer: boolean;
  stages: Stage[];
  moves: { from: string | null; to: string | null; status: string; comment: string; by: string | null; at: string }[];
  interviews: Interview[];
  scorecard: (Ref & { criteria: Criterion[] }) | null;
  candidate_detail: Partial<Candidate> & { name: string };
  comments: { text: string; by: string | null; at: string }[];
  offers: Offer[];
  evaluations: { mine: Evaluation | null; shown: Evaluation[]; hidden: number; average: string | null } | null;
};
export type Home = {
  employee: { id: string; name: string } | null;
  rights: Rights;
  to_evaluate: Application[];
  offers_to_approve: (Offer & { application_id: string; candidate: string })[];
  interviews: (Interview & { application_id: string; candidate: string; opening: string })[];
};
export type Internal = {
  employee: boolean;
  openings: Opening[];
  referable: { id: string; title: string; number: string }[];
  applications: { id: string; opening: string; status: string; status_label: string; created_at: string }[];
};
export type Report = { columns: string[]; rows: Record<string, string | number>[] };
export type Config = {
  checks: { code: string; label: string; ok: boolean; blocking: boolean; message: string; fix: string }[];
  settings: { key: string; code: string; label: string; type: string; section: string; value: unknown }[];
  next_requisition: string;
  next_opening: string;
  admin: boolean;
  reference: boolean;
};
export type HireForm = {
  employee_types: { id: string; name: string }[];
  contract_types: { code: string; name: string; kind: string }[];
};

export const me = (entity: number) => get<Home>("me", { entity });
export const lists = (entity: number) => get<Lists>("lists", { entity });
export const requisitions = (entity: number, status?: string) => get<Requisition[]>("requisitions", { entity, status });
export const openings = (entity: number, status?: string) => get<Opening[]>("openings", { entity, status });
export const openingDetail = (id: string, closed?: boolean) =>
  get<OpeningDetail>(`openings/${encodeURIComponent(id)}`, { closed: closed ? 1 : undefined });
export const internal = (entity: number) => get<Internal>("internal", { entity });
export const candidates = (entity: number, q?: string, pool?: string) =>
  get<Candidate[]>("candidates", { entity, q, pool });
export const candidateDetail = (id: string) => get<Candidate>(`candidates/${encodeURIComponent(id)}`);
export const applicationDetail = (id: string) => get<ApplicationDetail>(`applications/${encodeURIComponent(id)}`);
export const report = (entity: number, name: string, p: Params = {}) =>
  get<Report>(`reports/${encodeURIComponent(name)}`, { entity, ...p });
export const config = (entity: number) => get<Config>("config", { entity });
export const hireForm = (entity: number) => get<HireForm>("hire-form", { entity });

export const fileUrl = (path: string, p: Params = {}) => {
  const q = qs(p);
  return `/recruitment/file?path=${encodeURIComponent(path)}${q ? `&${q}` : ""}`;
};
