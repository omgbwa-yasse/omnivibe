/** Words written as [French, English] pairs, next to the screen that uses them. */
export function pair<T extends Record<string, readonly [string, string]>>(words: T) {
  const pick = (i: 0 | 1) =>
    Object.fromEntries(Object.entries(words).map(([k, v]) => [k, v[i]])) as { [K in keyof T]: string };
  const [fr, en] = [pick(0), pick(1)];
  return (locale: string) => (locale === "en" ? en : fr);
}
