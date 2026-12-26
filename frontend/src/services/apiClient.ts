const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "";
export const API_BASE_URL = rawBase.replace(/\/+$/, "");

const SESSION_TOKEN_KEY = "finbase_access_token";

// In-memory bearer token is the primary source of truth; sessionStorage keeps
// the opaque random session token across refreshes within the same browser tab
// (never stores passwords or PII, and clears on tab close, signout, or 401).
let memoryAccessToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

function readStoredToken(): string | null {
  try {
    return typeof window !== "undefined" ? window.sessionStorage.getItem(SESSION_TOKEN_KEY) : null;
  } catch {
    return null;
  }
}

export function getAccessToken(): string | null {
  if (memoryAccessToken) return memoryAccessToken;
  const stored = readStoredToken();
  if (stored) {
    memoryAccessToken = stored;
    return stored;
  }
  return null;
}

export function setAccessToken(token: string | null): void {
  memoryAccessToken = token;
  try {
    if (typeof window === "undefined") return;
    if (token) {
      window.sessionStorage.setItem(SESSION_TOKEN_KEY, token);
    } else {
      window.sessionStorage.removeItem(SESSION_TOKEN_KEY);
    }
  } catch {
    // ignore storage errors (e.g., restricted privacy mode)
  }
}

export function clearAccessToken(): void {
  setAccessToken(null);
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

function isTrustedApiPath(path: string): boolean {
  if (path.startsWith("/") && !path.startsWith("//")) {
    return true;
  }
  if (!API_BASE_URL) {
    return false;
  }
  try {
    return new URL(path).origin === new URL(API_BASE_URL).origin;
  } catch {
    return false;
  }
}

function buildAuthHeaders(path: string, extra?: HeadersInit): Record<string, string> {
  const headers: Record<string, string> = {};
  if (extra) {
    new Headers(extra).forEach((value, key) => {
      headers[key] = value;
    });
  }
  const token = getAccessToken();
  if (token && isTrustedApiPath(path) && !("authorization" in Object.fromEntries(Object.entries(headers).map(([k, v]) => [k.toLowerCase(), v])))) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

function isAuthCredentialEndpoint(path: string): boolean {
  return (
    path.startsWith("/api/v1/auth/signin") ||
    path.startsWith("/api/v1/auth/signup") ||
    path.startsWith("/api/v1/auth/forgot-password")
  );
}

function handleUnauthorized(path: string): void {
  if (isAuthCredentialEndpoint(path)) return;
  clearAccessToken();
  unauthorizedHandler?.();
}

export class ApiError extends Error {
  code: string;
  status: number;

  constructor(message: string, status: number, code = "API_ERROR") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const url = path.startsWith("http://") || path.startsWith("https://") ? path : `${API_BASE_URL}${path}`;
  const headers = buildAuthHeaders(path, {
    "Content-Type": "application/json",
    ...(init?.headers || {}),
  });

  const response = await fetch(url, {
    credentials: "include",
    ...init,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let code = "HTTP_ERROR";
    try {
      const payload = await response.json();
      if (payload?.error?.message) {
        message = payload.error.message;
        code = payload.error.code || code;
      } else if (payload?.detail) {
        message =
          typeof payload.detail === "string"
            ? payload.detail
            : JSON.stringify(payload.detail);
      }
    } catch {
      // ignore non-JSON error bodies
    }
    if (response.status === 401) {
      handleUnauthorized(path);
    }
    throw new ApiError(message, response.status, code);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export async function streamChatEvents(
  body: {
    query: string;
    conversation_id?: string | null;
    category_filter?: string | null;
    retrieval_strategy?: string | null;
  },
  handlers: {
    onMeta?: (data: {
      conversation_id: string;
      message_id: string;
      standalone_query: string;
      retrieval_strategy: string;
    }) => void;
    onToken?: (text: string) => void;
    onCitations?: (citations: import("../types/api").Citation[]) => void;
    onDone?: (data: {
      abstained: boolean;
      ambiguity_flagged: boolean;
      follow_up_suggestions: string[];
      usage: import("../types/api").UsageMetrics;
    }) => void;
    onError?: (err: { code: string; message: string }) => void;
  },
  signal?: AbortSignal,
): Promise<void> {
  const path = "/api/v1/chat/stream";
  const headers = buildAuthHeaders(path, {
    "Content-Type": "application/json",
  });

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    credentials: "include",
    headers,
    body: JSON.stringify(body),
    signal,
  });

  if (!response.ok || !response.body) {
    let msg = `Streaming request failed (${response.status})`;
    try {
      const data = await response.json();
      msg = data?.error?.message || msg;
    } catch {
      // noop
    }
    if (response.status === 401) {
      handleUnauthorized(path);
    }
    throw new ApiError(msg, response.status);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let sepIdx: number;
    while ((sepIdx = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, sepIdx).trim();
      buffer = buffer.slice(sepIdx + 2);
      if (!block) continue;

      let eventName = "message";
      let dataStr = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataStr += line.slice(5).trim();
        }
      }
      if (!dataStr) continue;
      const payload = JSON.parse(dataStr);

      if (eventName === "meta") handlers.onMeta?.(payload);
      else if (eventName === "token") handlers.onToken?.(payload.text || "");
      else if (eventName === "citations") handlers.onCitations?.(payload.citations || []);
      else if (eventName === "done") handlers.onDone?.(payload);
      else if (eventName === "error") handlers.onError?.(payload);
    }
  }
}
