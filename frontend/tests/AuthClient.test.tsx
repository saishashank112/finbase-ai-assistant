import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import {
  apiFetch,
  ApiError,
  clearAccessToken,
  getAccessToken,
  setAccessToken,
  setUnauthorizedHandler,
  streamChatEvents,
} from "../src/services/apiClient";
import { AuthProvider, useAuth } from "../src/contexts/AuthContext";
import { DashboardPage } from "../src/pages/DashboardPage";
import { apiService } from "../src/services/apiService";

describe("Bearer-token apiClient security & streaming", () => {
  const originalFetch = globalThis.fetch;

  beforeEach(() => {
    clearAccessToken();
    setUnauthorizedHandler(null);
    window.sessionStorage.clear();
  });

  afterEach(() => {
    globalThis.fetch = originalFetch;
    clearAccessToken();
    setUnauthorizedHandler(null);
  });

  it("attaches Authorization Bearer header for trusted API paths and blocks external leakage", async () => {
    setAccessToken("tok-abc-123");
    const fetchMock = vi.fn().mockImplementation(() =>
      Promise.resolve(
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    globalThis.fetch = fetchMock;

    await apiFetch("/api/v1/dashboard/summary");
    const [, firstInit] = fetchMock.mock.calls[0];
    expect((firstInit?.headers as Record<string, string>)["Authorization"]).toBe(
      "Bearer tok-abc-123",
    );

    await apiFetch("https://unrelated.example.com/pixel");
    const [, secondInit] = fetchMock.mock.calls[1];
    expect((secondInit?.headers as Record<string, string>)["Authorization"]).toBeUndefined();
  });

  it("attaches Bearer token to streaming chat requests", async () => {
    setAccessToken("stream-tok-999");
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(new TextEncoder().encode("event: token\ndata: {\"text\":\"Hi\"}\n\n"));
        controller.close();
      },
    });
    const fetchMock = vi.fn().mockResolvedValue(new Response(stream, { status: 200 }));
    globalThis.fetch = fetchMock;

    const tokens: string[] = [];
    await streamChatEvents(
      { query: "What is the UPI limit?" },
      { onToken: (t) => tokens.push(t) },
    );

    const [, init] = fetchMock.mock.calls[0];
    expect((init?.headers as Record<string, string>)["Authorization"]).toBe(
      "Bearer stream-tok-999",
    );
    expect(tokens).toEqual(["Hi"]);
  });

  it("clears token and invokes unauthorized handler on 401 for protected routes", async () => {
    setAccessToken("expired-tok");
    const onUnauth = vi.fn();
    setUnauthorizedHandler(onUnauth);
    globalThis.fetch = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ error: { code: "INVALID_SESSION", message: "Session expired." } }),
        { status: 401, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(apiFetch("/api/v1/dashboard/summary")).rejects.toBeInstanceOf(ApiError);
    expect(getAccessToken()).toBeNull();
    expect(window.sessionStorage.getItem("finbase_access_token")).toBeNull();
    expect(onUnauth).toHaveBeenCalledTimes(1);
  });
});

describe("AuthContext session persistence & DashboardPage Retry", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    clearAccessToken();
    window.sessionStorage.clear();
  });

  it("stores access_token on signin, persists in sessionStorage, and clears on signout", async () => {
    setAccessToken("stale-token");
    vi.spyOn(apiService, "getMe").mockRejectedValueOnce(new Error("Unauthenticated"));
    vi.spyOn(apiService, "signin").mockResolvedValue({
      user: {
        user_id: "u1",
        full_name: "Sai",
        email: "sai@finbase.test",
        created_at: "2026-12-26T00:00:00Z",
      },
      access_token: "live-session-token",
      token_type: "bearer",
      expires_at: "2027-01-25T00:00:00Z",
    });
    vi.spyOn(apiService, "signout").mockResolvedValue(undefined);

    function Probe() {
      const { user, signin, signout } = useAuth();
      return (
        <div>
          <span>{user ? user.full_name : "ANON"}</span>
          <button
            type="button"
            onClick={() => signin({ email: "sai@finbase.test", password: "Password1", remember_me: true })}
          >
            DoSignIn
          </button>
          <button type="button" onClick={() => signout()}>
            DoSignOut
          </button>
        </div>
      );
    }

    render(
      <AuthProvider>
        <Probe />
      </AuthProvider>,
    );

    expect(await screen.findByText("ANON")).toBeInTheDocument();
    fireEvent.click(screen.getByText("DoSignIn"));
    expect(await screen.findByText("Sai")).toBeInTheDocument();
    expect(window.sessionStorage.getItem("finbase_access_token")).toBe("live-session-token");

    fireEvent.click(screen.getByText("DoSignOut"));
    await waitFor(() => expect(screen.getByText("ANON")).toBeInTheDocument());
    expect(window.sessionStorage.getItem("finbase_access_token")).toBeNull();
  });

  it("retries dashboard fetch genuinely when Retry button is clicked", async () => {
    vi.spyOn(apiService, "getMe").mockResolvedValue({
      user_id: "u1",
      full_name: "Sai",
      email: "sai@finbase.test",
      created_at: "2026-12-26T00:00:00Z",
    });
    const summarySpy = vi
      .spyOn(apiService, "getDashboardSummary")
      .mockRejectedValueOnce(new ApiError("Temporary server error", 500))
      .mockResolvedValueOnce({
        user: {
          user_id: "u1",
          full_name: "Sai",
          email: "sai@finbase.test",
          created_at: "2026-12-26T00:00:00Z",
        },
        activity: {
          total_queries: 3,
          saved_answers_count: 1,
          last_activity_at: null,
          queries_this_week: 3,
          documents_accessed_count: 2,
          avg_response_time_ms: 850,
          daily_activity: [{ date: "2026-12-26", queries: 3 }],
        },
        recent_conversations: [],
        notifications: [],
      });
    vi.spyOn(apiService, "listDocuments").mockResolvedValue([]);

    render(
      <MemoryRouter>
        <AuthProvider>
          <DashboardPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Temporary server error/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Retry/i }));
    expect(await screen.findByRole("heading", { name: /Welcome, Sai/i })).toBeInTheDocument();
    expect(summarySpy).toHaveBeenCalledTimes(2);
  });
});
