"use client";

import type { CSSProperties } from "react";

import { APP_COLORS } from "@/lib/app-colors";
import { useIconStyle, type IconStyle } from "@/lib/icon-style";

/** Logo of an application, in the icon style the user chose in the settings. */
export function AppLogo({
  name,
  className = "size-14",
  style: forced,
}: {
  name: string;
  className?: string;
  bare?: boolean;
  style?: IconStyle;
}) {
  const chosen = useIconStyle();
  const style = forced ?? chosen;
  if (style === "realistic" || style === "flat") {
    const dir = style === "flat" ? "icons/flat" : "icons/realistic";
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={`/${dir}/${name}.webp`} alt="" className={`${className} shrink-0 rounded-[22%] object-contain`} />;
  }
  const c = APP_COLORS[name] ?? "#585858";
  const glyph = `url(/icons/glyph/${name}.webp)`;
  const tile: Record<Exclude<IconStyle, "realistic" | "flat">, CSSProperties> = {
    pastel: {
      background: `color-mix(in srgb, ${c} 16%, #fff)`,
      boxShadow: `inset 0 0 0 1px color-mix(in srgb, ${c} 25%, transparent)`,
    },
    gradient: {
      background: `linear-gradient(145deg, color-mix(in srgb, ${c} 70%, #fff), ${c} 55%, color-mix(in srgb, ${c} 75%, #000))`,
      boxShadow: `0 4px 10px -5px ${c}, inset 0 1px 0 rgba(255,255,255,.35)`,
    },
    duotone: {
      background: `radial-gradient(circle at 68% 68%, color-mix(in srgb, ${c} 24%, transparent) 0 38%, transparent 39%), #fff`,
      boxShadow: "0 1px 3px rgba(0,0,0,.12), inset 0 0 0 1px rgba(127,127,127,.18)",
    },
  };
  const ink = style === "gradient" ? "#fff" : c;
  const mask: CSSProperties = {
    background: ink,
    WebkitMaskImage: glyph,
    maskImage: glyph,
    WebkitMaskSize: "contain",
    maskSize: "contain",
    WebkitMaskRepeat: "no-repeat",
    maskRepeat: "no-repeat",
    WebkitMaskPosition: "center",
    maskPosition: "center",
  };
  return (
    <span
      aria-hidden
      className={`${className} relative inline-block shrink-0 overflow-hidden rounded-[22%]`}
      style={tile[style]}
    >
      <span className="absolute inset-[8%]" style={mask} />
    </span>
  );
}
