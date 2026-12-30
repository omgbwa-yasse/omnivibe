import { File, FileSpreadsheet, FileText, Presentation, StickyNote, type LucideIcon } from "lucide-react";

import type { Codec } from "./live";
import type { Kind } from "./types";

/** Icon and colour of each type of document. */
export const KIND: Record<Kind, { icon: LucideIcon; color: string }> = {
  file: { icon: File, color: "text-gray-600 dark:text-gray-400" },
  note: { icon: StickyNote, color: "text-amber-600 dark:text-amber-400" },
  word: { icon: FileText, color: "text-blue-700 dark:text-blue-400" },
  sheet: { icon: FileSpreadsheet, color: "text-green-700 dark:text-green-400" },
  slides: { icon: Presentation, color: "text-orange-700 dark:text-orange-400" },
};

/** The codecs load with their editor only: the list of documents stays light. */
export async function codecOf(kind: Kind): Promise<Codec | null> {
  if (kind === "note" || kind === "word") return (await import("./rich-schema")).richCodec;
  if (kind === "sheet") return (await import("./sheet/model")).sheetCodec;
  if (kind === "slides") return (await import("./slides/model")).slidesCodec;
  return null;
}
