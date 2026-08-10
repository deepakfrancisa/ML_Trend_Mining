"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import TopicList from "@/components/TopicList";
import { Topic } from "@/lib/types";

export default function MostCoveredTopicsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<Topic[]>(`/api/analysis/${id}/most-covered/`);

  return (
    <div>
      <PageHeader title="Most Covered Topics" subtitle="Research topics with the highest number of papers." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && <TopicList topics={data} />}
    </div>
  );
}
