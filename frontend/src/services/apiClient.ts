const rawBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "";
export const API_BASE_URL = rawBase.replace(/\/+$/, "");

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
  const url = `${API_BASE_URL}${path}`;
  const response = await fetch(url, {
    credentials: "include",
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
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
        message = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
      }
    } catch {
      // ignore non-JSON error bodies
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
  const response = await fetch(`${API_BASE_URL}/api/v1/chat/stream`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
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
