import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

interface PageHeaderProps {
  title: ReactNode;
  description?: ReactNode;
  /** Aktionen rechts (Buttons o. ä.) */
  actions?: ReactNode;
  /** z. B. Breadcrumb / Zurück-Link über dem Titel */
  eyebrow?: ReactNode;
  className?: string;
}

/** Einheitlicher Seitenkopf: Titel + Beschreibung + Aktionen. */
export function PageHeader({ title, description, actions, eyebrow, className }: PageHeaderProps) {
  return (
    <div className={cn("mb-6", className)}>
      {eyebrow && <div className="mb-1.5">{eyebrow}</div>}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight text-petrol-800">{title}</h1>
          {description && (
            <p className="mt-1 text-sm text-gray-600 max-w-2xl">{description}</p>
          )}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
      </div>
    </div>
  );
}
