"use client";

/**
 * TabCrossRefs — verlinkte Pflicht-Pills laut Mockup.
 *
 * Jede Cross-Ref ist eine petrol-light Pill mit Mono-ID + Titel.
 * Out-of-Scope-Refs (nicht in relevantIds) sowie [unbekannt]-Refs werden
 * disabled gerendert mit Tooltip — kein silent No-Op (Review-Fix #258).
 *
 * Zusaetzlich werden "setzt voraus"-Refs als gelbe Pills oben gruppiert.
 */

import { Badge } from "@/components/ui";

interface CrossRef {
  id: string;
  titel: string;
  tone?: "neutral" | "voraussetzt";
}

interface TabCrossRefsProps {
  refs: CrossRef[];
  onSwitchPflicht?: (id: string) => void;
  relevantIds?: Set<string>;
}

export function TabCrossRefs({
  refs,
  onSwitchPflicht,
  relevantIds,
}: TabCrossRefsProps) {
  return (
    <section>
      <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-petrol-800">
        <span aria-hidden className="text-cta">
          ●
        </span>
        Cross-Refs · verknuepfte Pflichten
      </h3>
      {refs.length === 0 ? (
        <p className="text-sm italic text-gray-500">
          Keine Cross-Refs hinterlegt.
        </p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {refs.map((r) => {
            const isUnknown = r.titel === "[unbekannt]";
            const isOutOfScope = !!(relevantIds && !relevantIds.has(r.id));
            const isDisabled = isUnknown || isOutOfScope;
            const tooltip = isUnknown
              ? "Verwandte Pflicht ist im Atlas nicht (mehr) auffindbar"
              : isOutOfScope
                ? "Diese Pflicht ist fuer Ihre Org nicht relevant"
                : "";
            const baseCls =
              "inline-flex items-center gap-1.5 rounded-full border border-petrol-100 bg-petrol-50 px-3 py-1.5 text-[0.8125rem] font-medium text-petrol-800";
            const enabledCls = "hover:bg-petrol-100 hover:border-petrol-300";
            const disabledCls = "cursor-not-allowed opacity-60";

            const pillInner = (
              <>
                {r.tone === "voraussetzt" && (
                  <Badge tone="yellow">setzt voraus</Badge>
                )}
                <span className="font-mono text-[11px] text-petrol-500">
                  {r.id}
                </span>
                <span>{r.titel}</span>
              </>
            );

            return onSwitchPflicht ? (
              <button
                key={r.id}
                type="button"
                onClick={() => onSwitchPflicht(r.id)}
                disabled={isDisabled}
                title={tooltip || undefined}
                className={`${baseCls} ${isDisabled ? disabledCls : enabledCls}`}
              >
                {pillInner}
              </button>
            ) : (
              <span
                key={r.id}
                title={tooltip || undefined}
                className={`${baseCls} ${isDisabled ? disabledCls : ""}`}
              >
                {pillInner}
              </span>
            );
          })}
        </div>
      )}
    </section>
  );
}
