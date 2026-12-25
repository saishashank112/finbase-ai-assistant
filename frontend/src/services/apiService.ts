import { apiFetch, API_BASE_URL } from "./apiClient";
import type {
  AuthResponse,
  ChatResponse,
  ConversationDetail,
  ConversationSummary,
  DashboardSummaryResponse,
  EvaluationRunListItem,
  EvaluationRunResult,
  FeedbackItem,
  HealthResponse,
  DocumentRecord,
  KnowledgeBaseStatus,
  QualityReportResponse,
  SavedAnswerRecord,
  UserProfile,
} from "../types/api";

export const apiService = {
  getHealth: () => apiFetch<HealthResponse>("/api/v1/health"),

  listConversations: () => apiFetch<ConversationSummary[]>("/api/v1/conversations"),

  getConversation: (conversationId: string) =>
    apiFetch<ConversationDetail>(`/api/v1/conversations/${encodeURIComponent(conversationId)}`),

  deleteConversation: (conversationId: string) =>
    apiFetch<void>(`/api/v1/conversations/${encodeURIComponent(conversationId)}`, {
      method: "DELETE",
    }),

  sendChat: (payload: {
    query: string;
    conversation_id?: string | null;
    category_filter?: string | null;
    retrieval_strategy?: string | null;
  }) =>
    apiFetch<ChatResponse>("/api/v1/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  submitFeedback: (payload: {
    message_id: string;
    conversation_id: string;
    rating: "up" | "down";
    comment?: string;
  }) =>
    apiFetch("/api/v1/feedback", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listDocuments: () => apiFetch<DocumentRecord[]>("/api/v1/knowledge-base/documents"),

  getKbStatus: () => apiFetch<KnowledgeBaseStatus>("/api/v1/knowledge-base/status"),

  getQualityReport: () => apiFetch<QualityReportResponse>("/api/v1/knowledge-base/quality-report"),

  getLatestEvaluation: () => apiFetch<EvaluationRunResult>("/api/v1/evaluation/results"),

  listEvaluationRuns: () => apiFetch<EvaluationRunListItem[]>("/api/v1/evaluation/runs"),

  // Authentication
  signup: (payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    terms_accepted: boolean;
  }) =>
    apiFetch<AuthResponse>("/api/v1/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  signin: (payload: { email: string; password: string; remember_me: boolean }) =>
    apiFetch<AuthResponse>("/api/v1/auth/signin", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  signout: () =>
    apiFetch<void>("/api/v1/auth/signout", {
      method: "POST",
    }),

  getMe: () => apiFetch<UserProfile>("/api/v1/auth/me"),

  forgotPassword: (email: string) =>
    apiFetch<{ message?: string }>("/api/v1/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),

  // Dashboard, Saved Answers, Feedback & Document Downloads
  getDashboardSummary: () =>
    apiFetch<DashboardSummaryResponse>("/api/v1/dashboard/summary"),

  listSavedAnswers: () => apiFetch<SavedAnswerRecord[]>("/api/v1/saved-answers"),

  saveAnswer: (payload: {
    message_id: string;
    conversation_id: string;
    question: string;
    answer: string;
    citations: import("../types/api").Citation[];
  }) =>
    apiFetch<SavedAnswerRecord>("/api/v1/saved-answers", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteSavedAnswer: (savedId: string) =>
    apiFetch<void>(`/api/v1/saved-answers/${encodeURIComponent(savedId)}`, {
      method: "DELETE",
    }),

  listFeedback: () => apiFetch<FeedbackItem[]>("/api/v1/feedback"),

  getDocumentUrl: (filename: string, inline = false) =>
    `${API_BASE_URL}/api/v1/knowledge-base/documents/${encodeURIComponent(filename)}/download?inline=${inline}`,
};
