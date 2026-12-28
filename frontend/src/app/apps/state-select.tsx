"use client";

/** State filter of a list as one dropdown, applied as soon as a value is chosen (submits its search form). */
export function StateSelect({
  label,
  value,
  options,
}: {
  label: string;
  value: string;
  options: { value: string; label: string }[];
}) {
  return (
    <select
      name="state"
      aria-label={label}
      defaultValue={value}
      className="input w-auto max-sm:max-w-[8.5rem]"
      onChange={(e) => e.currentTarget.form?.requestSubmit()}
    >
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}
