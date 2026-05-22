import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export type BadgeTone = "petrol" | "green" | "yellow" | "orange" | "red" | "gray";

const TONE: Record<BadgeTone, string> = {
  petrol: "bg-petrol-50 text-petrol-700 border-petrol-200",
  green: "bg-green-50 text-green-700 border-green-200",
  yellow: "bg-yellow-50 text-yellow-800 border-yellow-200",
  orange: "bg-orange-50 text-orange-700 border-orange-200",
  red: "bg-red-50 text-red-700 border-red-200",
  gray: "bg-gray-100 text-gray-600 border-gray-200",
};

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
  /** kleiner Punkt vor dem Label */
  dot?: boolean;
}

/** Status-/Kategorie-Chip. */
export function Badge({ tone = "gray", children, className, dot }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        TONE[tone],
        className
      )}
    >
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current opacity-70" />}
      {children}
    </span>
  );
}
