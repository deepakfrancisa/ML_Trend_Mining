"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import TopicList from "@/components/TopicList";
import { Topic } from "@/lib/types";

export default function EmergingTopicsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<Topic[]>(`/api/analysis/${id}/emerging/`);

  return (
    <div>
      <PageHeader
        title="Emerging Topics"
        subtitle="Topics showing significant growth over time, based on your uploaded dataset."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && <TopicList topics={data} />}
    </div>
  );
}
