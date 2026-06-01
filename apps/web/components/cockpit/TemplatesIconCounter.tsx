"use client";

/**
 * TemplatesIconCounter — Briefumschlag-Icon + Counter-Badge.
 *
 * Klein, dezent. Wenn count===0 wird das Icon ausgegraut und die Zahl in
 * gray-400 gerendert — die Pflicht hat noch keine Vorlage gepflegt.
 */

interface TemplatesIconCounterProps {
  count: number;
}

export function TemplatesIconCounter({ count }: TemplatesIconCounterProps) {
  const muted = count === 0;
  return (
    <span
      className={`inline-flex items-center gap-1 text-xs font-medium ${
        muted ? "text-gray-300" : "text-gray-500"
      }`}
      title={
        count === 0
          ? "Noch keine Vorlage gepflegt"
          : `${count} Vorlage${count === 1 ? "" : "n"}`
      }
    >
      <svg width="16" height="14" viewBox="0 0 16 14" aria-hidden="true">
        <rect
          x="0.5"
          y="0.5"
          width="15"
          height="13"
          rx="1.5"
          stroke="currentColor"
          fill="none"
        />
        <path d="M0.5 1 L8 8 L15.5 1" stroke="currentColor" fill="none" />
      </svg>
      <span>{count}</span>
    </span>
  );
}
