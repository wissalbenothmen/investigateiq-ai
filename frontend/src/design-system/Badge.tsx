import React from 'react'
import { cn } from '../lib/cn'

type BadgeVariant = 'neutral' | 'brand' | 'success' | 'warning' | 'danger' | 'info'

const VARIANT: Record<BadgeVariant, string> = {
  neutral: 'bg-surface-300/70 text-zinc-300 border border-surface-400/60',
  brand:   'bg-brand-500/15 text-brand-300 border border-brand-500/30',
  success: 'bg-success-500/15 text-success-400 border border-success-500/30',
  warning: 'bg-warning-500/15 text-warning-400 border border-warning-500/30',
  danger:  'bg-danger-500/15 text-danger-400 border border-danger-500/30',
  info:    'bg-info-500/15 text-info-400 border border-info-500/30',
}

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({ variant = 'neutral', className, children, ...props }) => (
  <span
    className={cn(
      'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium leading-none',
      VARIANT[variant],
      className,
    )}
    {...props}
  >
    {children}
  </span>
)

interface ClassBadgeProps {
  /** Pass any map from design-system/tokens.ts. */
  value: string
  classMap: Record<string, string>
  className?: string
}

/** Wrapper for token-driven badges (status, classification, significance…). */
export const TokenBadge: React.FC<ClassBadgeProps> = ({ value, classMap, className }) => (
  <span
    className={cn(
      'inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium leading-none capitalize',
      classMap[value] ?? VARIANT.neutral,
      className,
    )}
  >
    {value.replace(/_/g, ' ')}
  </span>
)
