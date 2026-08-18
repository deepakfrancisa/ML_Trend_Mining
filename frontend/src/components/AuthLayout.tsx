const NODES: [number, number][] = [
  [90, 110], [300, 110], [510, 110], [720, 110], [930, 110], [1130, 110],
  [195, 270], [405, 270], [615, 270], [825, 270], [1035, 270],
  [90, 430], [300, 430], [510, 430], [720, 430], [930, 430], [1130, 430],
  [195, 590], [405, 590], [615, 590], [825, 590], [1035, 590],
  [90, 730], [300, 730], [510, 730], [720, 730], [930, 730], [1130, 730],
];

const LINKS: [number, number][] = [
  [0, 6], [1, 6], [1, 7], [2, 7], [2, 8], [3, 8], [3, 9], [4, 9], [4, 10], [5, 10],
  [6, 11], [6, 12], [7, 12], [7, 13], [8, 13], [8, 14], [9, 14], [9, 15], [10, 15], [10, 16],
  [11, 17], [12, 17], [12, 18], [13, 18], [13, 19], [14, 19], [14, 20], [15, 20], [15, 21], [16, 21],
  [17, 22], [17, 23], [18, 23], [18, 24], [19, 24], [19, 25], [20, 25], [20, 26], [21, 26], [21, 27],
];

/** Decorative neural-network motif for the auth pages' dark background. Drawn
 * inline as SVG (no external image asset) so it renders instantly and needs
 * no hosting. */
function NeuralNetworkBackground() {
  return (
    <svg
      className="absolute inset-0 h-full w-full"
      viewBox="0 0 1200 800"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
    >
      {LINKS.map(([a, b], i) => (
        <line
          key={i}
          x1={NODES[a][0]}
          y1={NODES[a][1]}
          x2={NODES[b][0]}
          y2={NODES[b][1]}
          stroke="#2dd4bf"
          strokeOpacity={0.15}
          strokeWidth={1}
        />
      ))}
      {NODES.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={i % 4 === 0 ? 7 : 4} fill="#5eead4" fillOpacity={i % 4 === 0 ? 0.5 : 0.35} />
      ))}
    </svg>
  );
}

export default function AuthLayout({
  title,
  subtitle,
  children,
  highlights,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
  /** Optional marketing/feature panel shown alongside the form on large screens (e.g. login page only). */
  highlights?: React.ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-gradient-to-br from-slate-950 via-slate-900 to-teal-950 px-4 py-10">
      <NeuralNetworkBackground />
      <div
        className={
          highlights
            ? "relative z-10 grid w-full max-w-5xl gap-10 lg:grid-cols-[1.1fr_1fr] lg:items-center"
            : "relative z-10 w-full max-w-md"
        }
      >
        {highlights && <div className="hidden text-white lg:block">{highlights}</div>}
        <div className="mx-auto w-full max-w-md">
          <div className="mb-6 text-center text-white">
            <h1 className="text-xl font-semibold">Research Mining Platform</h1>
            <p className="mt-1 text-sm text-teal-200">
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
    </div>
  );
}
