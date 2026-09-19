export type Designation =
  | "student"
  | "scholar"
  | "assistant_professor"
  | "associate_professor"
  | "dean"
  | "hod";

export interface UserProfile {
  id: number;
  name: string;
  designation: Designation;
  institution: string;
  email: string;
  role: "user" | "admin";
  created_at: string;
}

export interface Dataset {
  id: number;
  filename: string;
  file_url: string | null;
  file_size: number;
  title_column: string | null;
  abstract_column: string | null;
  year_column: string | null;
  author_column: string | null;
  category_column: string | null;
  available_columns: string[];
  total_records: number;
  duplicate_records: number;
  missing_abstracts: number;
  missing_titles: number;
  missing_years: number;
  valid_records: number;
  encoding_used: string | null;
  validation_status: "pending" | "needs_mapping" | "valid" | "invalid";
  validation_errors: string[];
  is_demo: boolean;
  upload_date: string;
  updated_at: string;
  source: "upload" | "arxiv";
  collection_status: "queued" | "collecting" | "completed" | "failed";
  collection_progress: {
    papers_collected?: number;
    capped?: boolean;
  };
  collection_error: string | null;
  arxiv_category: string | null;
  arxiv_start_year: number | null;
  arxiv_end_year: number | null;
  arxiv_sample_size_per_year: number | null;
}

export interface Analysis {
  id: number;
  code: string;
  dataset: number;
  dataset_filename: string;
  status: "queued" | "processing" | "completed" | "failed";
  stage: string;
  error_message: string | null;
  total_topics: number;
  total_documents: number;
  outlier_count: number;
  year_min: number | null;
  year_max: number | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface TopicKeyword {
  keyword: string;
  weight: number;
}

export interface TopicTrendPoint {
  year: number;
  document_count: number;
  percentage: number;
}

export interface TopicSummary {
  id: number;
  topic_id: number;
  topic_name: string;
  document_count: number;
  percentage: number;
  trend_classification: "emerging" | "stable" | "declining" | "unknown";
  coverage_classification: "most_covered" | "moderate" | "less_covered";
  growth: number;
  top_keywords: string[];
}

export interface Topic extends TopicSummary {
  representative_docs: { title: string; year: number | null }[];
  first_year: number | null;
  last_year: number | null;
  keywords: TopicKeyword[];
  trend_points: TopicTrendPoint[];
}

export interface TopicRelationship {
  id: number;
  topic_a: number;
  topic_a_name: string;
  topic_b: number;
  topic_b_name: string;
  similarity: number;
}

export interface ResearchGap {
  id: number;
  topic_a: number;
  topic_a_name: string;
  topic_b: number | null;
  topic_b_name: string | null;
  overlap_level: string;
  recent_trend: string;
  potential_direction: string;
  evidence: Record<string, unknown>;
  created_at: string;
}

export interface ResearchSuggestion {
  id: number;
  title: string;
  description: string;
  evidence: Record<string, unknown>;
  supporting_topics: string[];
  keywords: string[];
  research_question: string;
  created_at: string;
}

export interface Summary {
  dataset_overview: Record<string, unknown>;
  major_findings: {
    most_covered_topics?: string[];
    less_covered_topics?: string[];
    emerging_topics?: string[];
    major_trends?: string;
    topic_classifier_accuracy?: number | null;
  };
  topic_insights: {
    important_research_areas?: string[];
    topic_relationships_summary?: string;
  };
  explainability_insights: Record<
    string,
    { sample_paper: string; confidence: number; top_keywords: { keyword: string; contribution: number }[] }
  >;
  research_opportunities: string[];
  recommended_directions: string[];
  generated_at: string;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  is_dataset_derived: boolean;
  created_at: string;
}
