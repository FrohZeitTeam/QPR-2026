/**
 * BrandMark — die QPR-2026-Bildmarke: ein abgerundetes Petrol-Quadrat mit den
 * vier A/B/C/D-Ampelpunkten (das Bewertungssystem = der USP als Marke).
 *
 * Die Punktfarben sind bewusst kräftige „Logo-Töne" (dekorativ, gut sichtbar auf
 * dem dunklen Petrol-Quadrat) — sie kodieren die vier Bewertungsstufen, sind aber
 * NICHT die WCAG-Text-Tokens (die sind für Text/Status optimiert).
 */
export function BrandMark({
  size = 32,
  className = "",
  title,
}: {
  size?: number;
  className?: string;
  title?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
      className={className}
    >
      {title ? <title>{title}</title> : null}
      <rect width="40" height="40" rx="9" fill="#1A5276" />
      {/* A · B · C · D — vier Bewertungsstufen als 2×2-Kachelraster (crisp ab 16px) */}
      <rect x="7" y="7" width="11" height="11" rx="3" fill="#2ECC71" />
      <rect x="22" y="7" width="11" height="11" rx="3" fill="#F4C20D" />
      <rect x="7" y="22" width="11" height="11" rx="3" fill="#E67E22" />
      <rect x="22" y="22" width="11" height="11" rx="3" fill="#E74C3C" />
    </svg>
  );
}
