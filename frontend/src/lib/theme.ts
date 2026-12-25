/** Colour of the top bar and of active buttons (style « violet » par défaut), chosen per user and kept in a cookie. */
export const THEME_COOKIE = "omni_theme";

export const THEMES = {
  purple: { fr: "Violet", en: "Purple", bg: "#71639e", hover: "#5f5386", subtle: "#efedf5" },
  plum: { fr: "Prune", en: "Plum", bg: "#714b67", hover: "#5e3e56", subtle: "#f3ecf1" },
  teal: { fr: "Sarcelle", en: "Teal", bg: "#017e84", hover: "#016a6f", subtle: "#e5f3f3" },
  blue: { fr: "Bleu", en: "Blue", bg: "#1d4ed8", hover: "#1a3fa8", subtle: "#e8eefc" },
  green: { fr: "Vert", en: "Green", bg: "#15803d", hover: "#116a32", subtle: "#e8f5ec" },
  red: { fr: "Bordeaux", en: "Burgundy", bg: "#9f1239", hover: "#86102f", subtle: "#fbe9ee" },
  orange: { fr: "Orange", en: "Orange", bg: "#c2410c", hover: "#a3370a", subtle: "#fdeee6" },
  slate: { fr: "Ardoise", en: "Slate", bg: "#334155", hover: "#273244", subtle: "#eef1f5" },
} as const;

export type ThemeName = keyof typeof THEMES;
export const DEFAULT_THEME: ThemeName = "purple";
export const themeOf = (v: string | undefined): ThemeName => (v && v in THEMES ? (v as ThemeName) : DEFAULT_THEME);
