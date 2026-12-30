"use client";

import { useState } from "react";

/** Tags typed on one line, separated by commas; saved when the field is left. */
export function TagsField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string[];
  onChange: (v: string[]) => void;
}) {
  const [text, setText] = useState(value.join(", "));
  const save = () => {
    const next = [
      ...new Set(
        text
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      ),
    ].sort();
    if (next.join() !== [...value].sort().join()) onChange(next);
  };
  return (
    <label className="grid gap-1 text-sm">
      {label}
      <input
        className="input"
        placeholder="client, budget"
        value={text}
        onChange={(e) => setText(e.target.value)}
        onBlur={save}
        onKeyDown={(e) => e.key === "Enter" && save()}
      />
    </label>
  );
}
