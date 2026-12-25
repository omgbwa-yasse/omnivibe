import { Field } from "@/components/form";
import type { Section } from "@/lib/analytic";

/** One percentage per active section of the axis (RG02: the filled ones must add up to 100). */
export function ShareFields({
  sections,
  values = {},
  legend,
  hint,
}: {
  sections: Section[];
  values?: Record<string, string>;
  legend: string;
  hint: string;
}) {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="text-sm font-medium">{legend}</legend>
      <p className="text-sm text-muted">{hint}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        {sections.map((s) => (
          <Field
            key={s.id}
            name={`share_${s.id}`}
            label={`${s.code} — ${s.name} (%)`}
            inputMode="decimal"
            defaultValue={values[s.id] ?? ""}
          />
        ))}
      </div>
    </fieldset>
  );
}
