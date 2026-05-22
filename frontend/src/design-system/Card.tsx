import React from 'react'
import { cn } from '../lib/cn'

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  hover?: boolean
  glow?: boolean
}

export const Card: React.FC<CardProps> = ({ className, hover = false, glow = false, children, ...props }) => (
  <div
    className={cn(
      'iiq-card relative overflow-hidden',
      hover && 'iiq-card-hover cursor-pointer',
      glow && 'shadow-glow',
      className,
    )}
    {...props}
  >
    {children}
  </div>
)

export const CardHeader: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn('flex items-start justify-between gap-3 p-5 pb-3', className)} {...p} />
)

export const CardBody: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn('px-5 pb-5', className)} {...p} />
)

export const CardFooter: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn('px-5 py-3 border-t border-surface-300/60 bg-surface-50/40', className)} {...p} />
)
