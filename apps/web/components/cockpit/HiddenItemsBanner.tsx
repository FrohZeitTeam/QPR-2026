"use client";

/**
 * HiddenItemsBanner — "N versteckt — alle zeigen" Footer.
 *
 * Subtiler Hinweis am Listenende, dass Items ausgeblendet sind.
 */

interface HiddenItemsBannerProps {
  count: number;
  onShowAll: () => void;
}

export function HiddenItemsBanner({ count, onShowAll }: HiddenItemsBannerProps) {
  if (count <= 0) return null;
  return (
    <div className="mt-2 flex items-center gap-2 border-t border-dashed border-gray-300 px-4 py-2.5 text-sm text-gray-500">
      <span aria-hidden="true">▼</span>
      <span>
        {count} {count === 1 ? "Pflicht versteckt" : "Pflichten versteckt"}
      </span>
      <button
        type="button"
        onClick={onShowAll}
        className="ml-auto font-medium text-petrol-600 hover:text-petrol-700"
      >
        alle zeigen →
      </button>
    </div>
  );
}
