"use client";

import RequireAuth from "@/components/RequireAuth";
import TopNav from "@/components/TopNav";
import { AnalysisSidebar } from "@/components/Sidebar";
import { AnalysisProvider, useAnalysis } from "@/lib/AnalysisContext";

function AnalysisChrome({ analysisId, children }: { analysisId: number; children: React.ReactNode }) {
  const { analysis, loading } = useAnalysis();

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <div className="flex flex-1">
        <AnalysisSidebar analysisId={analysisId} analysisCode={analysis?.code} />
        <main className="flex-1 p-6">
          {loading ? (
            <p className="text-sm text-slate-400">Loading analysis...</p>
          ) : !analysis ? (
            <p className="text-sm text-rose-500">Analysis not found.</p>
          ) : (
            <>
              {analysis.status !== "completed" && (
                <div
                  className={`mb-4 rounded-lg px-4 py-3 text-sm ${
                    analysis.status === "failed"
                      ? "bg-rose-50 text-rose-700"
                      : "bg-amber-50 text-amber-700"
                  }`}
                >
                  {analysis.status === "failed"
                    ? `Analysis failed: ${analysis.error_message}`
                    : `Analysis is still ${analysis.status} (stage: ${analysis.stage.replace(/_/g, " ")}). Some modules may be unavailable until it completes.`}
                </div>
              )}
              {children}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default function AnalysisLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: { id: string };
}) {
  const analysisId = Number(params.id);
  return (
    <RequireAuth>
      <AnalysisProvider analysisId={analysisId}>
        <AnalysisChrome analysisId={analysisId}>{children}</AnalysisChrome>
      </AnalysisProvider>
    </RequireAuth>
  );
}
