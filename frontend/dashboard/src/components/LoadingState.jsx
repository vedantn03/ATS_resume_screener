export function SkeletonBlock({ children }) {
  return <div aria-busy="true" aria-live="polite">{children}</div>;
}

export function StatSkeleton({ count = 6 }) {
  return (
    <SkeletonBlock>
      <div className="grid grid-stats">
        {Array.from({ length: count }).map((_, index) => (
          <div key={index} className="card">
            <div className="skeleton skeleton-line w-40" />
            <div className="skeleton skeleton-line w-60" style={{ height: 22 }} />
            <div className="skeleton skeleton-line w-30" />
          </div>
        ))}
      </div>
    </SkeletonBlock>
  );
}

export function TableSkeleton({ rows = 6 }) {
  return (
    <SkeletonBlock>
      <div className="card">
        <div className="skeleton skeleton-line w-60" />
        {Array.from({ length: rows }).map((_, index) => (
          <div key={index} className="skeleton skeleton-row" />
        ))}
      </div>
    </SkeletonBlock>
  );
}

export function DetailsSkeleton() {
  return (
    <SkeletonBlock>
      <div className="card">
        <div style={{ display: 'flex', gap: 20, alignItems: 'center' }}>
          <div className="skeleton" style={{ width: 96, height: 96, borderRadius: '50%' }} />
          <div style={{ flex: 1 }}>
            <div className="skeleton skeleton-line w-60" style={{ height: 18 }} />
            <div className="skeleton skeleton-line w-40" />
            <div className="skeleton skeleton-line w-30" />
          </div>
        </div>
      </div>
      <div className="grid grid-half" style={{ marginTop: 16 }}>
        <div className="card">
          <div className="skeleton skeleton-line w-40" />
          <div className="skeleton skeleton-line" />
          <div className="skeleton skeleton-line w-60" />
        </div>
        <div className="card">
          <div className="skeleton skeleton-line w-40" />
          <div className="skeleton skeleton-line" />
          <div className="skeleton skeleton-line w-60" />
        </div>
      </div>
    </SkeletonBlock>
  );
}

export default function LoadingState({ variant = 'table', count }) {
  if (variant === 'stats') return <StatSkeleton count={count} />;
  if (variant === 'details') return <DetailsSkeleton />;
  return <TableSkeleton rows={count} />;
}
