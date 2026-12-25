import { Field, Select, TextArea } from "@/components/form";

export type MetaField = {
  code: string;
  name: string;
  help?: string;
  data_type: string;
  required: boolean;
  readonly: boolean;
  group?: string;
  value: unknown;
  options: { value: string; label: string }[];
};

const STRUCTURE = "Métadonnées de structure";

function groups(fields: MetaField[]): [string, MetaField[]][] {
  const m = new Map<string, MetaField[]>();
  for (const f of fields) {
    const g = f.group || STRUCTURE;
    m.set(g, [...(m.get(g) ?? []), f]);
  }
  // Structural metadata first, the ISAD(G) description folded below.
  return [...m.entries()].sort(([a], [b]) => (a === STRUCTURE ? -1 : b === STRUCTURE ? 1 : a.localeCompare(b)));
}

function Input({ f }: { f: MetaField }) {
  const name = `m_${f.code}`;
  const value = f.value == null ? "" : String(f.value);
  const common = { label: f.name, required: f.required, hint: f.help || undefined, disabled: f.readonly };
  switch (f.data_type) {
    case "long_text":
      return <TextArea name={name} defaultValue={value} rows={3} {...common} />;
    case "list":
      return (
        <Select name={name} defaultValue={value} options={[{ value: "", label: "—" }, ...f.options]} {...common} />
      );
    case "boolean":
      return (
        <label className="flex items-center gap-2 text-sm">
          <input type="hidden" name="bool_fields" value={f.code} />
          <input type="checkbox" name={name} defaultChecked={f.value === true} disabled={f.readonly} /> {f.name}
        </label>
      );
    default: {
      const type =
        { integer: "number", decimal: "text", date: "date", email: "email", url: "url" }[f.data_type] ?? "text";
      return (
        <Field
          name={name}
          type={type}
          defaultValue={value}
          inputMode={f.data_type === "decimal" ? "decimal" : undefined}
          {...common}
        />
      );
    }
  }
}

/** The inputs of a type's profile, by group; the ISAD(G) description is folded. */
export function MetadataInputs({ fields }: { fields: MetaField[] }) {
  return (
    <div className="w-full space-y-3">
      {groups(fields).map(([g, list]) =>
        g === STRUCTURE ? (
          <fieldset key={g} className="grid gap-3 sm:grid-cols-2">
            <legend className="mb-1 text-sm font-semibold">{g}</legend>
            {list.map((f) => (
              <Input key={f.code} f={f} />
            ))}
          </fieldset>
        ) : (
          <details key={g} className="rounded-md border border-line p-3">
            <summary className="cursor-pointer text-sm font-semibold">{g}</summary>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {list.map((f) => (
                <Input key={f.code} f={f} />
              ))}
            </div>
          </details>
        ),
      )}
    </div>
  );
}

/** Read-only display of the values filled in (empty fields hidden). */
export function MetadataValues({ fields }: { fields: MetaField[] }) {
  const filled = fields.filter((f) => f.value !== null && f.value !== undefined && f.value !== "");
  if (!filled.length) return <p className="text-sm text-muted">Aucune métadonnée renseignée.</p>;
  const show = (f: MetaField) =>
    f.data_type === "list"
      ? (f.options.find((o) => o.value === f.value)?.label ?? String(f.value))
      : f.data_type === "boolean"
        ? f.value
          ? "Oui"
          : "Non"
        : String(f.value);
  return (
    <dl className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[minmax(140px,auto)_1fr]">
      {filled.map((f) => (
        <div key={f.code} className="contents">
          <dt className="text-muted">{f.name}</dt>
          <dd className="whitespace-pre-line">{show(f)}</dd>
        </div>
      ))}
    </dl>
  );
}
