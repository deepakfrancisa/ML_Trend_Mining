export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-6">
      <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
    </div>
  );
}

export function LoadingState() {
  return <p className="text-sm text-slate-400">Loading...</p>;
}

export function ErrorState({ message }: { message: string }) {
  return <p className="text-sm text-rose-600">{message}</p>;
}

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="card p-8 text-center text-sm text-slate-400">{message}</div>
  );
}

export function KeywordPills({ keywords }: { keywords: string[] }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {keywords.map((k) => (
        <span key={k} className="rounded-full bg-brand-50 px-2 py-0.5 text-xs text-brand-700">
          {k}
        </span>
      ))}
    </div>
  );
}

export function TrendBadge({ trend }: { trend: string }) {
  const styles: Record<string, string> = {
    emerging: "bg-emerald-100 text-emerald-700",
    stable: "bg-slate-100 text-slate-600",
    declining: "bg-rose-100 text-rose-700",
    unknown: "bg-slate-100 text-slate-400",
  };
  return <span className={`badge ${styles[trend] ?? styles.unknown}`}>{trend}</span>;
}

export function CoverageBadge({ coverage }: { coverage: string }) {
  const styles: Record<string, string> = {
    most_covered: "bg-brand-100 text-brand-800",
    moderate: "bg-slate-100 text-slate-600",
    less_covered: "bg-amber-100 text-amber-700",
  };
  const labels: Record<string, string> = {
    most_covered: "most covered",
    moderate: "moderate",
    less_covered: "less covered",
  };
  return <span className={`badge ${styles[coverage] ?? styles.moderate}`}>{labels[coverage] ?? coverage}</span>;
}
