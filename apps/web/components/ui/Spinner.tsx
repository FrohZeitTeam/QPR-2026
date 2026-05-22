import { cn } from "@/lib/cn";

interface SpinnerProps {
  /** px-Größe (Default 16) */
  size?: number;
  className?: string;
  label?: string;
}

/** Schlichter, barrierefreier Lade-Spinner. */
export function Spinner({ size = 16, className, label = "Lädt …" }: SpinnerProps) {
  return (
    <svg
      className={cn("animate-spin", className)}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      role="status"
      aria-label={label}
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path
        className="opacity-90"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
      />
    </svg>
  );
}
