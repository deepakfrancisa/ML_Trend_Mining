"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import api, { apiErrorMessage } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";
import { useAnalysis } from "@/lib/AnalysisContext";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import { useToast } from "@/components/Toast";
import { SummaryReport } from "@/components/SummaryReport";
import { Summary } from "@/lib/types";

export default function SummaryPage() {
  const { id } = useParams();
  const { analysis } = useAnalysis();
  const { data, loading, error } = useApiData<Summary>(`/api/analysis/${id}/summary/`);
  const { show } = useToast();
  const [exporting, setExporting] = useState(false);

  async function exportPdf() {
    setExporting(true);
    try {
      const resp = await api.get(`/api/analysis/${id}/summary/pdf/`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `${analysis?.code ?? "analysis"}-summary.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      show(apiErrorMessage(err, "Could not export PDF."), "error");
    } finally {
      setExporting(false);
    }
  }

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <PageHeader title="Summary" subtitle="A concise research intelligence report generated from all analysis modules." />
        <button className="btn-primary" onClick={exportPdf} disabled={exporting}>
          {exporting ? "Exporting..." : "Export Summary as PDF"}
        </button>
      </div>

      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}

      {data && <SummaryReport data={data} />}
    </div>
  );
}
