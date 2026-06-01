"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";
import Link from "next/link";
import { cn } from "@/lib/cn";
import { Spinner } from "./Spinner";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "success";
export type ButtonSize = "sm" | "md" | "lg";

const VARIANT: Record<ButtonVariant, string> = {
  primary: "bg-cta text-white border-transparent hover:bg-cta-hover shadow-sm",
  secondary:
    "bg-white text-petrol-700 border-gray-300 hover:bg-gray-50 hover:border-gray-400",
  ghost: "bg-transparent text-petrol-700 border-transparent hover:bg-petrol-50",
  danger: "bg-ampel-rot text-white border-transparent hover:brightness-110 shadow-sm",
  success: "bg-ampel-gruen text-white border-transparent hover:brightness-110 shadow-sm",
};

const SIZE: Record<ButtonSize, string> = {
  sm: "text-xs px-2.5 py-1.5 gap-1.5 min-h-[34px]",
  md: "text-sm px-4 py-2 gap-2 min-h-[40px]",
  lg: "text-base px-5 py-2.5 gap-2 min-h-[44px]",
};

const BASE =
  "inline-flex items-center justify-center rounded-md border font-medium transition-colors " +
  "focus:outline-none focus-visible:ring-2 focus-visible:ring-cta focus-visible:ring-offset-1 " +
  "disabled:opacity-50 disabled:cursor-not-allowed";

interface CommonProps {
  variant?: ButtonVariant;
  size?: ButtonSize;
  fullWidth?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
}

interface ButtonProps
  extends CommonProps,
    ButtonHTMLAttributes<HTMLButtonElement> {
  loading?: boolean;
}

export function Button({
  variant = "primary",
  size = "md",
  fullWidth,
  leftIcon,
  rightIcon,
  loading,
  className,
  children,
  disabled,
  ...rest
}: ButtonProps) {
  return (
    <button
      disabled={disabled || loading}
      className={cn(BASE, VARIANT[variant], SIZE[size], fullWidth && "w-full", className)}
      {...rest}
    >
      {loading ? <Spinner size={size === "sm" ? 14 : 16} /> : leftIcon}
      {children}
      {!loading && rightIcon}
    </button>
  );
}

interface ButtonLinkProps extends CommonProps {
  href: string;
  children: ReactNode;
  className?: string;
  /** externe Links öffnen in neuem Tab */
  external?: boolean;
}

/** Gleiches Aussehen wie Button, aber als Next-Link (Navigation). */
export function ButtonLink({
  href,
  variant = "primary",
  size = "md",
  fullWidth,
  leftIcon,
  rightIcon,
  className,
  external,
  children,
}: ButtonLinkProps) {
  const cls = cn(BASE, VARIANT[variant], SIZE[size], fullWidth && "w-full", className);
  if (external) {
    return (
      <a href={href} target="_blank" rel="noreferrer" className={cls}>
        {leftIcon}
        {children}
        {rightIcon}
      </a>
    );
  }
  return (
    <Link href={href} className={cls}>
      {leftIcon}
      {children}
      {rightIcon}
    </Link>
  );
}
