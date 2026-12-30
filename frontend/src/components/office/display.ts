/** The four displays of the documents; the choice is kept on the device. */
export const DISPLAYS = ["mosaic-thumbs", "mosaic", "list-thumbs", "list"] as const;
export type Display = (typeof DISPLAYS)[number];

export const displayOf = (value: string | undefined): Display => DISPLAYS.find((d) => d === value) ?? "list";
