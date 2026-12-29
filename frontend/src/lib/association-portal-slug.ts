export function associationPortalSlug(name: string, id: number): string {
  const nameSlug = name
    .normalize("NFKD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return `${nameSlug || "association"}-${id}`;
}

export function isAssociationPortalSlug(value: string): boolean {
  return /^.+-\d+$/.test(value);
}
