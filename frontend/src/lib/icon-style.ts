"use client";

import { createContext, createElement, useContext, type ReactNode } from "react";

/** Style of the application icons for the whole platform, set by a super administrator in the settings
 *  (GET/PUT /api/v1/config/icon-style). The root layout reads it and hands it down through this context. */
export const ICON_STYLES = ["realistic", "flat", "pastel", "gradient", "duotone"] as const;
export type IconStyle = (typeof ICON_STYLES)[number];

export const ICON_STYLE_LABELS: Record<IconStyle, { fr: string; en: string }> = {
  realistic: { fr: "Réaliste", en: "Realistic" },
  flat: { fr: "Plat", en: "Flat" },
  pastel: { fr: "Pastel", en: "Pastel" },
  gradient: { fr: "Dégradé", en: "Gradient" },
  duotone: { fr: "Bicolore", en: "Duotone" },
};

export const DEFAULT_ICON_STYLE: IconStyle = "realistic";

export function iconStyleOf(v: unknown): IconStyle {
  return ICON_STYLES.includes(v as IconStyle) ? (v as IconStyle) : DEFAULT_ICON_STYLE;
}

const Ctx = createContext<IconStyle>(DEFAULT_ICON_STYLE);

export function IconStyleProvider({ style, children }: { style: IconStyle; children: ReactNode }) {
  return createElement(Ctx.Provider, { value: style }, children);
}

export function useIconStyle(): IconStyle {
  return useContext(Ctx);
}
