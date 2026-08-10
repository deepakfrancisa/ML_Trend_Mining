"use client";

import { useEffect, useState } from "react";
import api from "./api";

export function useApiData<T>(url: string | null, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!url) return;
    let active = true;
    setLoading(true);
    setError(null);
    api
      .get<T>(url)
      .then((resp) => {
        if (active) setData(resp.data);
      })
      .catch((err) => {
        if (active) setError(err?.response?.data?.detail ?? "Failed to load data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps]);

  return { data, loading, error };
}
