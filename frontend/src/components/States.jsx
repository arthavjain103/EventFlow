import { AlertTriangle, SearchX } from 'lucide-react';
import Button from './Button';

export function EmptyState({ icon: Icon = SearchX, title, message, actionLabel, onAction }) {
  return (
    <div role="status" className="flex flex-col items-center rounded-3xl border border-dashed border-ink-900/15 bg-white/60 px-6 py-14 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <Icon className="h-7 w-7" aria-hidden />
      </div>
      <h3 className="mt-4 text-lg font-bold text-ink-900">{title}</h3>
      {message && <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-ink-500">{message}</p>}
      {actionLabel && onAction && (
        <Button className="mt-5" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export function ErrorState({ title = 'Something went wrong', message, onRetry }) {
  return (
    <div role="alert" className="flex flex-col items-center rounded-3xl border border-red-200 bg-red-50/70 px-6 py-12 text-center">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white text-red-500 shadow-sm">
        <AlertTriangle className="h-7 w-7" aria-hidden />
      </div>
      <h3 className="mt-4 text-lg font-bold text-ink-900">{title}</h3>
      {message && <p className="mt-1.5 max-w-md text-sm leading-relaxed text-ink-500">{message}</p>}
      {onRetry && (
        <Button variant="outline" className="mt-5 bg-white" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

export function EventCardSkeleton() {
  return (
    <div aria-hidden className="overflow-hidden rounded-3xl border border-ink-900/5 bg-white shadow-card">
      <div className="aspect-[16/9] animate-pulse bg-cream-200" />
      <div className="space-y-3 p-5">
        <div className="h-3 w-20 animate-pulse rounded-full bg-cream-200" />
        <div className="h-5 w-3/4 animate-pulse rounded bg-cream-200" />
        <div className="h-4 w-full animate-pulse rounded bg-cream-200" />
        <div className="h-4 w-2/3 animate-pulse rounded bg-cream-200" />
        <div className="flex items-center justify-between pt-2">
          <div className="h-6 w-16 animate-pulse rounded bg-cream-200" />
          <div className="h-9 w-24 animate-pulse rounded-lg bg-cream-200" />
        </div>
      </div>
    </div>
  );
}

export function SkeletonGrid({ count = 6 }) {
  return (
    <div role="status" aria-label="Loading events" className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
      {Array.from({ length: count }).map((_, i) => (
        <EventCardSkeleton key={i} />
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 5, cols = 5 }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-2">
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className="flex gap-3">
          {Array.from({ length: cols }).map((_, c) => (
            <div key={c} className="h-10 flex-1 animate-pulse rounded-lg bg-cream-200" />
          ))}
        </div>
      ))}
    </div>
  );
}
