import React from 'react'
import { cn } from '../lib/cn'

export const Skeleton: React.FC<{ className?: string }> = ({ className }) => (
  <div className={cn('iiq-shimmer rounded-md bg-surface-300/40', className)} />
)

export const SkeletonCard: React.FC = () => (
  <div className="iiq-card p-5">
    <div className="flex items-center justify-between mb-4">
      <Skeleton className="h-3 w-24" />
      <Skeleton className="h-8 w-8 rounded-lg" />
    </div>
    <Skeleton className="h-8 w-20 mb-2" />
    <Skeleton className="h-3 w-32" />
  </div>
)
