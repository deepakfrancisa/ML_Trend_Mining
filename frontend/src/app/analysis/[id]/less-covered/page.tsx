"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import TopicList from "@/components/TopicList";
import { Topic } from "@/lib/types";

export default function LessCoveredTopicsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<Topic[]>(`/api/analysis/${id}/less-covered/`);

  return (
    <div>
      <PageHeader
        title="Less Covered Topics"
        subtitle="Topics with comparatively low research coverage in this dataset — potential research opportunities."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && <TopicList topics={data} showOpportunity />}
    </div>
  );
}
