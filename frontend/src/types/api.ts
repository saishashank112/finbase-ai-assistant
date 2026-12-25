export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  llm_provider: string;
  llm_model: string;
  llm_configured: boolean;
  embedding_model: string;
  retrieval_strategy: string;
  use_reranker: boolean;
  vector_store_ready: boolean;
  indexed_chunks: number;
  warnings: string[];
}

export interface Citation {
  citation_id: string;
  chunk_id: string;
  source_filename: string;
  document_title: string;
  document_code: string;
  document_category: string;
  section_number: string;
  section_title: string;
  page_number: number;
  page_end?: number | null;
  excerpt: string;
  relevance_score: number;
  retrieval_method: string;
  content_role: string;
  data_quality_flags: string[];
}

export interface UsageMetrics {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  retrieval_latency_ms: number;
  generation_latency_ms: number;
  total_latency_ms: number;
  llm_provider: string;
  llm_model: string;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  query: string;
  standalone_query: string;
  answer: string;
  citations: Citation[];
  abstained: boolean;
  ambiguity_flagged: boolean;
  follow_up_suggestions: string[];
  retrieval_strategy: string;
  usage: UsageMetrics;
}

export interface MessageRecord {
  message_id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  standalone_query?: string | null;
  citations: Citation[];
  abstained: boolean;
  ambiguity_flagged: boolean;
  follow_up_suggestions: string[];
  usage?: UsageMetrics | null;
  feedback_rating?: "up" | "down" | null;
  created_at: string;
}

export interface ConversationSummary {
  conversation_id: string;
  title: string;
  preview: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail {
  conversation_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: MessageRecord[];
}

export interface DocumentRecord {
  filename: string;
  document_title: string;
  document_code: string;
  effective_date: string;
  issuing_authority: string;
  classification: string;
  page_count: number;
  document_category: string;
  sha256: string;
  processing_status: string;
  raw_sections_count: number;
  canonical_chunks_count: number;
  duplicate_chunks_count: number;
  tables_extracted: number;
  missing_toc_sections: string[];
  anomaly_count: number;
  currency_glyph_replacements: number;
}

export interface KnowledgeBaseStatus {
  ready: boolean;
  collection_name: string;
  embedding_model: string;
  embedding_dimension: number | null;
  chunk_strategy_version: string;
  chunk_size_tokens: number;
  chunk_overlap_tokens: number;
  documents_count: number;
  total_pages: number;
  indexed_canonical_chunks: number;
  total_extracted_units: number;
  duplicate_units_detected: number;
  duplicate_clusters_count: number;
  flagged_anomalies_count: number;
  last_ingested_at: string | null;
}

export interface AnomalyItem {
  code: string;
  severity: "high" | "medium" | "low";
  source_filename: string;
  document_code: string;
  section_number: string;
  page_number: number;
  description: string;
}

export interface QualityReportResponse {
  generated_at: string | null;
  currency_normalization_summary: Record<string, number>;
  duplicate_summary: Record<string, number>;
  anomalies: AnomalyItem[];
  missing_toc_sections: Record<string, string[]>;
}

export interface EvaluationSummaryMetrics {
  dataset_size: number;
  evaluated_count: number;
  mode: string;
  retrieval_strategy: string;
  use_reranker: boolean;
  top_k: number;
  recall_at_3: number | null;
  recall_at_5: number | null;
  precision_at_3: number | null;
  precision_at_5: number | null;
  mrr: number | null;
  answer_correctness: number | null;
  groundedness: number | null;
  citation_accuracy: number | null;
  abstention_accuracy: number | null;
  avg_retrieval_latency_ms: number | null;
  p95_retrieval_latency_ms: number | null;
  avg_total_latency_ms: number | null;
  error_rate: number;
  total_tokens: number;
  estimated_cost_usd: number;
}

export interface EvaluationRunResult {
  run_id: string;
  created_at: string;
  embedding_model: string;
  llm_provider: string | null;
  llm_model: string | null;
  summary: EvaluationSummaryMetrics;
  by_category: Record<string, Record<string, number | null>>;
  cases: Array<Record<string, unknown>>;
  notes: string[];
}

export interface UserProfile {
  user_id: string;
  full_name: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  user: UserProfile;
  access_token: string;
  token_type: string;
  expires_at: string;
}

export interface DailyActivityPoint {
  date: string;
  queries: number;
}

export interface UserActivitySummary {
  total_queries: number;
  saved_answers_count: number;
  last_activity_at: string | null;
  queries_this_week: number;
  documents_accessed_count: number;
  avg_response_time_ms: number | null;
  daily_activity: DailyActivityPoint[];
}

export interface DashboardNotification {
  id: string;
  title: string;
  detail: string;
  severity: "warning" | "info";
}

export interface DashboardSummaryResponse {
  user: UserProfile;
  activity: UserActivitySummary;
  recent_conversations: ConversationSummary[];
  notifications: DashboardNotification[];
}

export interface SavedAnswerRecord {
  saved_id: string;
  message_id: string;
  conversation_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  created_at: string;
}

export interface FeedbackItem {
  feedback_id: string;
  message_id: string;
  conversation_id: string;
  rating: "up" | "down";
  comment: string | null;
  answer_preview: string;
  created_at: string;
}

export interface EvaluationRunListItem {
  run_id: string;
  mode: string;
  created_at: string;
  summary: EvaluationSummaryMetrics;
}
