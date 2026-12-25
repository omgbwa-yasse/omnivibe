import { CircleCheck, CircleX, Info, TriangleAlert, type LucideIcon } from "lucide-react";

import type { Tone } from "@/lib/labels";

/** Status pill (design.md §7). No server code: usable from client and server components. */
const BADGE: Record<Tone, string> = {
  neutral: "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300",
  brand: "bg-brand-subtle text-brand",
  success: "bg-success-subtle text-success-text dark:bg-success/20 dark:text-green-300",
  warning: "bg-warning-subtle text-warning-text dark:bg-warning/20 dark:text-amber-300",
  danger: "bg-danger-subtle text-danger-text dark:bg-danger/25 dark:text-red-300",
  info: "bg-info-subtle text-info-text dark:bg-info/20 dark:text-cyan-300",
};

/** Colour never carries meaning alone (design.md §6): each semantic tone also has a shape. */
const ICON: Partial<Record<Tone, LucideIcon>> = {
  success: CircleCheck,
  warning: TriangleAlert,
  danger: CircleX,
  info: Info,
};

export function Badge({
  tone = "neutral",
  icon = true,
  children,
}: {
  tone?: Tone;
  /** Show the tone's shape; turn off only where the label already says the state. */
  icon?: boolean;
  children: React.ReactNode;
}) {
  const Icon = icon ? ICON[tone] : undefined;
  return (
    <span
      className={`inline-flex min-w-[3ch] items-center justify-center gap-1 rounded-full px-[0.8em] py-[0.25em] text-xs leading-tight font-medium whitespace-nowrap ${BADGE[tone]}`}
    >
      {Icon && <Icon className="size-3 shrink-0" aria-hidden strokeWidth={2.25} />}
      {children}
    </span>
  );
}
