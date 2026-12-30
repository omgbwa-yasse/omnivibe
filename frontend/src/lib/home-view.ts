/** Displays of the applications page; each person's choice is kept in their account (/api/v1/config/home-view). */
export const HOME_VIEWS = ["category", "mosaic", "list", "alphabetical"] as const;
export type HomeView = (typeof HOME_VIEWS)[number];
export const homeViewOf = (value: unknown): HomeView => HOME_VIEWS.find((v) => v === value) ?? "category";
