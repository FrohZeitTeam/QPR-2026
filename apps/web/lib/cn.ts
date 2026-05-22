/** Winziger Klassen-Joiner (kein clsx/cva nötig). Filtert falsy-Werte. */
export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}
