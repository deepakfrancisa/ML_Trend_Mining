"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "./api";
import { Analysis } from "./types";

interface AnalysisContextValue {
  analysis: Analysis | null;
  loading: boolean;
  refresh: () => Promise<void>;
}

const AnalysisContext = createContext<AnalysisContextValue>({
  analysis: null,
  loading: true,
  refresh: async () => {},
});

export function AnalysisProvider({
  analysisId,
  children,
}: {
  analysisId: number;
  children: React.ReactNode;
}) {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const resp = await api.get<Analysis>(`/api/analysis/${analysisId}/`);
      setAnalysis(resp.data);
    } finally {
      setLoading(false);
    }
  }, [analysisId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return (
    <AnalysisContext.Provider value={{ analysis, loading, refresh }}>{children}</AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  return useContext(AnalysisContext);
}
