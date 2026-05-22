"use client";

interface ExpiryBadgeProps {
  validUntil: string | null;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

export function ExpiryBadge({ validUntil }: ExpiryBadgeProps) {
  if (!validUntil) {
    return <span className="text-gray-400 text-sm">–</span>;
  }

  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const expDate = new Date(validUntil);
  expDate.setHours(0, 0, 0, 0);

  const diffDays = Math.ceil(
    (expDate.getTime() - today.getTime()) / (1000 * 60 * 60 * 24)
  );

  const formatted = formatDate(validUntil);

  if (diffDays < 0) {
    // Expired
    return (
      <span className="inline-flex items-center gap-1.5 text-sm font-medium text-red-700">
        <span className="w-2 h-2 rounded-full bg-ampel-rot flex-shrink-0" />
        {formatted}
        <span className="text-xs font-normal">(abgelaufen)</span>
      </span>
    );
  }

  if (diffDays <= 30) {
    // Expiring very soon
    return (
      <span className="inline-flex items-center gap-1.5 text-sm font-medium text-red-600">
        <span className="w-2 h-2 rounded-full bg-ampel-rot flex-shrink-0" />
        {formatted}
        <span className="text-xs font-normal">({diffDays} Tage)</span>
      </span>
    );
  }

  if (diffDays <= 90) {
    // Expiring soon
    return (
      <span className="inline-flex items-center gap-1.5 text-sm font-medium text-yellow-700">
        <span className="w-2 h-2 rounded-full bg-ampel-gelb flex-shrink-0" />
        {formatted}
        <span className="text-xs font-normal">({diffDays} Tage)</span>
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 text-sm text-gray-600">
      <span className="w-2 h-2 rounded-full bg-ampel-gruen flex-shrink-0" />
      {formatted}
    </span>
  );
}
