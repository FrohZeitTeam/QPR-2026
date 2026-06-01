"use client";

/**
 * EntwurfToggle — iOS-style Switch "Auch Entwurfs-Pflichten zeigen (N)".
 *
 * Default OFF. Wenn aktiv, blendet das Dashboard auch Pflichten mit
 * Reifegrad="entwurf" ein. Tooltip ueber das "i"-Icon klaert auf, dass
 * Entwurfs-Pflichten nicht juristisch geprueft sind.
 */

interface EntwurfToggleProps {
  checked: boolean;
  count: number;
  onChange: (next: boolean) => void;
}

export function EntwurfToggle({ checked, count, onChange }: EntwurfToggleProps) {
  return (
    <label className="inline-flex cursor-pointer select-none items-center gap-2 text-sm text-gray-600">
      <span className="relative inline-flex h-[18px] w-8 items-center">
        <input
          type="checkbox"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
          className="peer sr-only"
        />
        <span
          aria-hidden
          className="absolute inset-0 rounded-full bg-gray-300 transition-colors peer-checked:bg-petrol-700"
        />
        <span
          aria-hidden
          className="absolute left-0.5 top-0.5 h-[14px] w-[14px] rounded-full bg-white transition-transform peer-checked:translate-x-3.5"
        />
      </span>
      <span>
        Auch Entwurfs-Pflichten zeigen{" "}
        <span className="text-xs text-gray-400">({count})</span>
      </span>
      <span
        className="grid h-3.5 w-3.5 cursor-help place-items-center rounded-full bg-gray-200 text-[10px] font-bold italic text-gray-500"
        title="Entwurfs-Pflichten sind KI-gestützt recherchiert, aber noch nicht juristisch geprüft. Status-Override jederzeit möglich."
        aria-label="Info: Entwurfs-Pflichten sind nicht juristisch geprüft"
      >
        i
      </span>
    </label>
  );
}
