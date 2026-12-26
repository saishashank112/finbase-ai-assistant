import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "../src/App";
import { apiService } from "../src/services/apiService";
import { clearAccessToken, setAccessToken } from "../src/services/apiClient";

Element.prototype.scrollTo = vi.fn();

vi.mock("../src/services/apiService", () => ({
  apiService: {
    getHealth: vi.fn().mockResolvedValue({
      status: "ok",
      app_name: "FinBase AI Assistant",
      version: "1.0.0",
      environment: "test",
      llm_provider: "gemini",
      llm_model: "gemini-2.5-flash",
      llm_configured: false,
      embedding_model: "BAAI/bge-small-en-v1.5",
      retrieval_strategy: "hybrid",
      use_reranker: false,
      vector_store_ready: true,
      indexed_chunks: 142,
      warnings: [],
    }),
    listConversations: vi.fn().mockResolvedValue([]),
    getMe: vi.fn().mockRejectedValue(new Error("Unauthenticated")),
    signup: vi.fn(),
    signin: vi.fn(),
    signout: vi.fn().mockResolvedValue(undefined),
    forgotPassword: vi.fn(),
    getDashboardSummary: vi.fn().mockResolvedValue({
      user: {
        user_id: "guest",
        full_name: "Guest",
        email: "guest@finbase.local",
        created_at: "2026-12-25T12:00:00Z",
      },
      activity: {
        total_queries: 0,
        saved_answers_count: 0,
        last_activity_at: null,
        queries_this_week: 0,
        documents_accessed_count: 0,
        avg_response_time_ms: null,
        daily_activity: [
          { date: "2026-12-19", queries: 0 },
          { date: "2026-12-20", queries: 0 },
          { date: "2026-12-21", queries: 0 },
          { date: "2026-12-22", queries: 0 },
          { date: "2026-12-23", queries: 0 },
          { date: "2026-12-24", queries: 0 },
          { date: "2026-12-25", queries: 0 },
        ],
      },
      recent_conversations: [],
      notifications: [
        {
          id: "llm-key",
          title: "LLM API key required for live chat",
          detail: "Configure GEMINI_API_KEY in backend/.env.",
          severity: "warning",
        },
      ],
    }),
    listDocuments: vi.fn().mockResolvedValue([
      {
        filename: "sample_1.pdf",
        document_title: "Fixed Deposits and Wealth Products",
        document_code: "FB-POL-FD-2026",
        effective_date: "2026-01-01",
        issuing_authority: "FinBase",
        classification: "Official",
        page_count: 24,
        document_category: "Fixed Deposits & Wealth",
        sha256: "abc",
        processing_status: "processed",
        raw_sections_count: 100,
        canonical_chunks_count: 20,
        duplicate_chunks_count: 80,
        tables_extracted: 10,
        missing_toc_sections: [],
        anomaly_count: 0,
        currency_glyph_replacements: 10,
      },
    ]),
    listSavedAnswers: vi.fn().mockResolvedValue([]),
    listFeedback: vi.fn().mockResolvedValue([]),
    getDocumentUrl: vi.fn(
      (filename: string, inline = false) =>
        `/api/v1/knowledge-base/documents/${filename}/download?inline=${inline}`,
    ),
  },
}));

describe("FinBase Direct Dashboard & Landing Flows", () => {
  beforeEach(() => {
    clearAccessToken();
    window.sessionStorage.clear();
  });

  it("renders the public landing page with direct Open Dashboard button and no Sign In CTA", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(
      await screen.findByText(/Get Instant Answers to Your FinBase Queries/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Get Answers in 3 Simple Steps/i)).toBeInTheDocument();
    expect(screen.getByText(/Explore Support Topics/i)).toBeInTheDocument();
    expect(screen.getByText(/Ready to Get Help\?/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Open Dashboard/i })).toHaveAttribute(
      "href",
      "/dashboard",
    );
    expect(screen.queryByRole("link", { name: /Support Login/i })).not.toBeInTheDocument();
  });

  it("opens /dashboard directly without requiring sign-in and validates empty Ask submit", async () => {
    window.history.pushState({}, "", "/dashboard");
    render(<App />);

    expect(await screen.findByRole("heading", { name: /Welcome to FinBase/i })).toBeInTheDocument();
    expect(screen.getByText(/No activity yet/i)).toBeInTheDocument();
    expect(screen.getByText(/No conversations yet/i)).toBeInTheDocument();
    expect(screen.getByText(/Fixed Deposits and Wealth Products/i)).toBeInTheDocument();

    // Empty Ask submission shows inline validation instead of navigating
    fireEvent.click(screen.getByRole("button", { name: /Send question to FinBase AI Assistant/i }));
    expect(
      await screen.findByText(/Please enter a question to ask FinBase AI Assistant/i),
    ).toBeInTheDocument();
  });

  it("redirects legacy /signin and /signup routes straight to /dashboard", async () => {
    window.history.pushState({}, "", "/signin");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Welcome to FinBase/i })).toBeInTheDocument();
  });

  it("shows authenticated user name when a valid session token is present", async () => {
    setAccessToken("tok-user-1");
    vi.mocked(apiService.getMe).mockResolvedValueOnce({
      user_id: "u1",
      full_name: "Asha Rao",
      email: "asha@finbase.test",
      created_at: "2026-12-25T12:00:00Z",
    });

    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Welcome, Asha Rao/i })).toBeInTheDocument();
  });
});
