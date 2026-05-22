import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

// ─── Alert / Callout ───────────────────────────────────────────────────────────

export type AlertTone = "info" | "success" | "warning" | "error";

const ALERT_TONE: Record<AlertTone, string> = {
  info: "bg-petrol-50 border-petrol-200 text-petrol-800",
  success: "bg-green-50 border-green-200 text-green-800",
  warning: "bg-yellow-50 border-yellow-300 text-yellow-900",
  error: "bg-red-50 border-red-200 text-red-800",
};

interface AlertProps {
  tone?: AlertTone;
  title?: ReactNode;
  children?: ReactNode;
  className?: string;
  icon?: ReactNode;
}

/** Hinweis-/Status-Box (Info, Erfolg, Warnung, Fehler). */
export function Alert({ tone = "info", title, children, className, icon }: AlertProps) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn("rounded-lg border px-4 py-3 text-sm", ALERT_TONE[tone], className)}
    >
      <div className="flex gap-2.5">
        {icon && <span className="mt-0.5 shrink-0">{icon}</span>}
        <div className="space-y-0.5">
          {title && <p className="font-semibold">{title}</p>}
          {children && <div className="text-sm opacity-90">{children}</div>}
        </div>
      </div>
    </div>
  );
}

// ─── Empty State ────────────────────────────────────────────────────────────────

interface EmptyStateProps {
  icon?: ReactNode;
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  className?: string;
}

/** Platzhalter für leere Listen/Bereiche. */
export function EmptyState({ icon, title, description, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center text-center px-6 py-12 rounded-xl border border-dashed border-gray-300 bg-gray-50/50",
        className
      )}
    >
      {icon && <div className="mb-3 text-gray-400">{icon}</div>}
      <p className="text-sm font-semibold text-gray-700">{title}</p>
      {description && <p className="mt-1 text-sm text-gray-500 max-w-sm">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

// ─── Skeleton ────────────────────────────────────────────────────────────────────

/** Lade-Platzhalter (Pulse). */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-md bg-gray-200", className)} />;
}
