/** Declarative description of the 14 reference lists of module 31 (03-configuration.md §2). */

export type Input =
  | { name: string; kind: "text" | "number" | "date"; required?: boolean; step?: string }
  | { name: string; kind: "bool" }
  | { name: string; kind: "ref"; list: string; required?: boolean }
  | { name: string; kind: "choice"; options: string[]; required?: boolean };

export type ListSpec = {
  prefix: string;
  /** Columns shown in the table (API field names). */
  columns: string[];
  inputs: Input[];
  /** Rows with `is_active` are archived; the others (rules, requirements) are deleted when unused. */
  archivable: boolean;
  /** Rows can be changed in place (pay grades are dated: a revaluation adds a row, RG02). */
  editable: boolean;
};

const code: Input = { name: "code", kind: "text", required: true };
const name: Input = { name: "name", kind: "text", required: true };

export const LISTS: ListSpec[] = [
  { prefix: "job-families", columns: ["code", "name"], inputs: [code, name], archivable: true, editable: true },
  {
    prefix: "jobs",
    columns: ["code", "name", "isco_code", "default_category"],
    inputs: [
      code,
      name,
      { name: "family", kind: "ref", list: "job-families" },
      { name: "isco_code", kind: "text" },
      { name: "default_category", kind: "text" },
    ],
    archivable: true,
    editable: true,
  },
  { prefix: "employee-types", columns: ["code", "name"], inputs: [code, name], archivable: true, editable: true },
  {
    prefix: "contract-types",
    columns: ["code", "name", "kind", "max_duration_months", "max_renewals", "requires_visa"],
    inputs: [
      code,
      name,
      {
        name: "kind",
        kind: "choice",
        required: true,
        options: ["permanent", "fixed_term", "temporary", "apprenticeship", "internship"],
      },
      { name: "max_duration_months", kind: "number" },
      { name: "max_renewals", kind: "number" },
      { name: "requires_visa", kind: "bool" },
    ],
    archivable: true,
    editable: true,
  },
  { prefix: "agreements", columns: ["code", "name"], inputs: [code, name], archivable: true, editable: true },
  {
    prefix: "pay-grades",
    columns: ["category", "step", "minimum_salary", "currency", "effective_from", "next_step"],
    inputs: [
      { name: "agreement", kind: "ref", list: "agreements", required: true },
      { name: "category", kind: "text", required: true },
      { name: "step", kind: "text" },
      { name: "minimum_salary", kind: "number", step: "0.01", required: true },
      { name: "currency", kind: "text", required: true },
      { name: "effective_from", kind: "date", required: true },
      { name: "next_step", kind: "text" },
      { name: "next_step_after_months", kind: "number" },
    ],
    archivable: false,
    editable: false,
  },
  {
    prefix: "probation-rules",
    columns: ["category", "max_months", "max_renewals"],
    inputs: [
      { name: "contract_type", kind: "ref", list: "contract-types", required: true },
      { name: "category", kind: "text" },
      { name: "max_months", kind: "number", required: true },
      { name: "max_renewals", kind: "number" },
    ],
    archivable: false,
    editable: true,
  },
  {
    prefix: "notice-rules",
    columns: ["category", "min_seniority_months", "notice_days"],
    inputs: [
      { name: "category", kind: "text" },
      { name: "min_seniority_months", kind: "number", required: true },
      { name: "notice_days", kind: "number", required: true },
    ],
    archivable: false,
    editable: true,
  },
  {
    prefix: "suspension-reasons",
    columns: ["code", "name", "protected"],
    inputs: [code, name, { name: "protected", kind: "bool" }],
    archivable: true,
    editable: true,
  },
  {
    prefix: "exit-reasons",
    columns: ["code", "name", "requires_notice", "requires_motive", "severance_eligible", "is_dismissal"],
    inputs: [
      code,
      name,
      { name: "requires_notice", kind: "bool" },
      { name: "requires_motive", kind: "bool" },
      { name: "severance_eligible", kind: "bool" },
      { name: "allowed_when_protected", kind: "bool" },
      { name: "is_dismissal", kind: "bool" },
    ],
    archivable: true,
    editable: true,
  },
  {
    prefix: "document-types",
    columns: ["code", "name", "has_expiry", "confidential"],
    inputs: [code, name, { name: "has_expiry", kind: "bool" }, { name: "confidential", kind: "bool" }],
    archivable: true,
    editable: true,
  },
  {
    prefix: "document-requirements",
    columns: ["foreigners_only", "minors_only", "blocking"],
    inputs: [
      { name: "document_type", kind: "ref", list: "document-types", required: true },
      { name: "employee_type", kind: "ref", list: "employee-types" },
      { name: "contract_type", kind: "ref", list: "contract-types" },
      { name: "foreigners_only", kind: "bool" },
      { name: "minors_only", kind: "bool" },
      { name: "blocking", kind: "bool" },
    ],
    archivable: false,
    editable: true,
  },
  {
    prefix: "checklist-templates",
    columns: ["code", "name", "kind"],
    inputs: [
      code,
      name,
      { name: "kind", kind: "choice", required: true, options: ["onboarding", "offboarding"] },
      { name: "employee_type", kind: "ref", list: "employee-types" },
    ],
    archivable: true,
    editable: true,
  },
  {
    prefix: "metadata",
    columns: ["code", "label", "data_type", "required", "searchable"],
    inputs: [
      { name: "employee_type", kind: "ref", list: "employee-types", required: true },
      { name: "code", kind: "text", required: true },
      { name: "label", kind: "text", required: true },
      {
        name: "data_type",
        kind: "choice",
        required: true,
        options: ["text", "integer", "decimal", "date", "boolean", "choice"],
      },
      { name: "required", kind: "bool" },
      { name: "searchable", kind: "bool" },
    ],
    archivable: true,
    editable: true,
  },
];

/** Reference lists a form needs for its selects. */
export const refLists = (spec: ListSpec) => [
  ...new Set(spec.inputs.flatMap((i) => (i.kind === "ref" ? [i.list] : []))),
];
