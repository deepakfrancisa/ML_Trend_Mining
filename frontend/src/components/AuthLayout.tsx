export default function AuthLayout({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-900 via-brand-800 to-brand-600 px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center text-white">
          <h1 className="text-xl font-semibold">Research Mining Platform</h1>
          <p className="mt-1 text-sm text-brand-100">
            Emerging Trends in Machine Learning — BERTopic &amp; Explainable AI
          </p>
        </div>
        <div className="card p-8">
          <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
          <p className="mb-6 mt-1 text-sm text-slate-500">{subtitle}</p>
          {children}
        </div>
      </div>
    </div>
  );
}
