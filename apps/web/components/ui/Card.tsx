import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** Hover-Hervorhebung (z. B. für klickbare Karten) */
  interactive?: boolean;
}

/** Container-Karte: weißer Grund, dezenter Rahmen + Schatten. */
export function Card({ interactive, className, children, ...rest }: CardProps) {
  return (
    <div
      className={cn(
        "bg-white rounded-xl border border-gray-200 shadow-sm",
        interactive && "transition-shadow hover:shadow-md",
        className
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

interface SectionProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
}

export function CardHeader({ className, children, ...rest }: SectionProps) {
  return (
    <div className={cn("px-5 py-4 border-b border-gray-100", className)} {...rest}>
      {children}
    </div>
  );
}

export function CardTitle({ className, children, ...rest }: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3 className={cn("text-base font-semibold text-petrol-800", className)} {...rest}>
      {children}
    </h3>
  );
}

export function CardBody({ className, children, ...rest }: SectionProps) {
  return (
    <div className={cn("px-5 py-4", className)} {...rest}>
      {children}
    </div>
  );
}

export function CardFooter({ className, children, ...rest }: SectionProps) {
  return (
    <div className={cn("px-5 py-3 border-t border-gray-100 bg-gray-50/50 rounded-b-xl", className)} {...rest}>
      {children}
    </div>
  );
}
