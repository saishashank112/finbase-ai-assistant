import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import App from "../src/App";
import { apiService } from "../src/services/apiService";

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
    signup: vi.fn().mockResolvedValue({
      user: {
        user_id: "u1",
        full_name: "Asha Rao",
        email: "asha@finbase.test",
        created_at: "2026-12-25T12:00:00Z",
      },
      access_token: "tok",
      token_type: "bearer",
      expires_at: "2027-01-01T12:00:00Z",
    }),
    signin: vi.fn().mockRejectedValue(new Error("Invalid email address or password.")),
    signout: vi.fn().mockResolvedValue(undefined),
    forgotPassword: vi
      .fn()
      .mockRejectedValue(
        new Error("Password reset emails are not configured in this environment yet."),
      ),
    getDashboardSummary: vi.fn().mockResolvedValue({
      user: {
        user_id: "u1",
        full_name: "Asha Rao",
        email: "asha@finbase.test",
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

describe("FinBase Public Landing, Auth & Dashboard Flows", () => {
  beforeEach(() => {
    vi.mocked(apiService.getMe).mockRejectedValue(new Error("Unauthenticated"));
  });

  it("renders the public landing page with hero, categories, steps, and footer", async () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(
      await screen.findByText(/Get Instant Answers to Your FinBase Queries/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Get Answers in 3 Simple Steps/i)).toBeInTheDocument();
    expect(screen.getByText(/Explore Support Topics/i)).toBeInTheDocument();
    expect(screen.getByText(/Ready to Get Help\?/i)).toBeInTheDocument();
    expect(screen.getByText(/Sample Preview Quotes/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Support Login/i })).toBeInTheDocument();
  });

  it("redirects unauthenticated access to /dashboard to /signin", async () => {
    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Sign In to FinBase/i })).toBeInTheDocument();
  });

  it("validates signup form fields before calling API", async () => {
    window.history.pushState({}, "", "/signup");
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Create Your Account/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Create Account/i }));
    expect(await screen.findByText(/Please enter your full name/i)).toBeInTheDocument();
    expect(screen.getByText(/Please enter a valid email address/i)).toBeInTheDocument();
    expect(screen.getByText(/Please agree to the Terms of Service/i)).toBeInTheDocument();

    // Fill valid values and submit
    fireEvent.change(screen.getByLabelText(/Full Name/i), { target: { value: "Asha Rao" } });
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: "asha@finbase.test" },
    });
    fireEvent.change(screen.getByLabelText(/^Password$/i), { target: { value: "StrongPass1" } });
    fireEvent.change(screen.getByLabelText(/Confirm Password/i), {
      target: { value: "StrongPass1" },
    });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /Create Account/i }));

    await waitFor(() => expect(apiService.signup).toHaveBeenCalledTimes(1));
  });

  it("renders authenticated DashboardPage with real zero states and validates empty Ask submit", async () => {
    vi.mocked(apiService.getMe).mockResolvedValue({
      user_id: "u1",
      full_name: "Asha Rao",
      email: "asha@finbase.test",
      created_at: "2026-12-25T12:00:00Z",
    });

    window.history.pushState({}, "", "/dashboard");
    render(<App />);

    expect(await screen.findByRole("heading", { name: /Welcome, Asha Rao/i })).toBeInTheDocument();
    expect(screen.getByText(/No activity yet/i)).toBeInTheDocument();
    expect(screen.getByText(/No conversations yet/i)).toBeInTheDocument();
    expect(screen.getByText(/Fixed Deposits and Wealth Products/i)).toBeInTheDocument();

    // Empty Ask submission shows inline validation instead of navigating
    fireEvent.click(screen.getByRole("button", { name: /Send question to FinBase AI Assistant/i }));
    expect(
      await screen.findByText(/Please enter a question to ask FinBase AI Assistant/i),
    ).toBeInTheDocument();
  });
});
