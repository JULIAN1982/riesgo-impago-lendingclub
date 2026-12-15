import type { ComponentProps } from 'react'
import { cn } from '@/lib/utils'

export function Tarjeta({ className, ...props }: ComponentProps<'section'>) {
  return <section className={cn('rounded-xl border bg-card p-5', className)} {...props} />
}
