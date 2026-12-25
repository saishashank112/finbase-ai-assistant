import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  ExternalLink,
  FileText,
  Lightbulb,
  Loader2,
  PlusCircle,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import type { Citation, HealthResponse, MessageRecord } from "../types/api";
import { streamChatEvents } from "../services/apiClient";
import { apiService } from "../services/apiService";
import { MessageBubble } from "../components/chat/MessageBubble";
import { CitationDrawer } from "../components/citations/CitationDrawer";
import { ErrorBanner } from "../components/common/UiPrimitives";

const RELATED_DEFAULTS = [
  "What is the daily UPI transaction limit?",
  "What is the foreclosure charge before and after 24 months?",
  "Compare Neo, Luxe, and Metal credit card fees.",
  "What documents are required for Video KYC?",
];

interface ChatPageProps {
  conversationId: string | null;
  messages: MessageRecord[];
  onMessagesChange: React.Dispatch<React.SetStateAction<MessageRecord[]>>;
  onConversationCreated: (id: string) => void;
  onNewConversation: () => void;
  onSelectConversation: (id: string) => void;
  health: HealthResponse | null;
  retrievalStrategy: string;
  categoryFilter: string;
  onCategoryFilterChange: (cat: string) => void;
}

export function ChatPage({
  conversationId,
  messages,
  onMessagesChange,
  onConversationCreated,
  onNewConversation,
  onSelectConversation,
  health,
  retrievalStrategy,
  categoryFilter,
  onCategoryFilterChange,
}: ChatPageProps) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const dispatchedQueryRef = useRef<string | null>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, isStreaming]);

  useEffect(() => {
    apiService
      .listSavedAnswers()
      .then((list) => setSavedIds(new Set(list.map((s) => s.message_id))))
      .catch(() => {});
  }, []);

  // Honor ?category=, ?conversation=, and ?q= navigation from Dashboard
  useEffect(() => {
    const cat = searchParams.get("category");
    const convParam = searchParams.get("conversation");
    const qParam = searchParams.get("q");

    if (cat !== null) {
      onCategoryFilterChange(cat);
    }
    if (convParam && convParam !== conversationId) {
      onSelectConversation(convParam);
    }
    if (qParam && dispatchedQueryRef.current !== qParam && !isStreaming) {
      dispatchedQueryRef.current = qParam;
      sendMessage(qParam);
      const next = new URLSearchParams(searchParams);
      next.delete("q");
      setSearchParams(next, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const sendMessage = async (textOverride?: string) => {
    const query = (textOverride ?? input).trim();
    if (!query || isStreaming) return;

    setInput("");
    setError(null);
    setIsStreaming(true);

    const tempUserId = `tmp-u-${Date.now()}`;
    const tempBotId = `tmp-a-${Date.now()}`;
    const nowIso = new Date().toISOString();

    const userMsg: MessageRecord = {
      message_id: tempUserId,
      conversation_id: conversationId || "pending",
      role: "user",
      content: query,
      citations: [],
      abstained: false,
      ambiguity_flagged: false,
      follow_up_suggestions: [],
      created_at: nowIso,
    };

    const botPlaceholder: MessageRecord = {
      message_id: tempBotId,
      conversation_id: conversationId || "pending",
      role: "assistant",
      content: "",
      citations: [],
      abstained: false,
      ambiguity_flagged: false,
      follow_up_suggestions: [],
      created_at: nowIso,
    };

    onMessagesChange((prev) => [...prev, userMsg, botPlaceholder]);

    try {
      await streamChatEvents(
        {
          query,
          conversation_id: conversationId,
          category_filter: categoryFilter || null,
          retrieval_strategy: retrievalStrategy || null,
        },
        {
          onMeta: (meta) => {
            if (!conversationId) onConversationCreated(meta.conversation_id);
            onMessagesChange((prev) =>
              prev.map((m) =>
                m.message_id === tempBotId
                  ? {
                      ...m,
                      message_id: meta.message_id,
                      conversation_id: meta.conversation_id,
                      standalone_query: meta.standalone_query,
                    }
                  : m,
              ),
            );
          },
          onToken: (token) => {
            onMessagesChange((prev) => {
              const copy = [...prev];
              const lastIdx = copy.length - 1;
              if (lastIdx >= 0 && copy[lastIdx].role === "assistant") {
                copy[lastIdx] = {
                  ...copy[lastIdx],
                  content: copy[lastIdx].content + token,
                };
              }
              return copy;
            });
          },
          onCitations: (citations) => {
            onMessagesChange((prev) => {
              const copy = [...prev];
              const lastIdx = copy.length - 1;
              if (lastIdx >= 0 && copy[lastIdx].role === "assistant") {
                copy[lastIdx] = { ...copy[lastIdx], citations };
              }
              return copy;
            });
          },
          onDone: (doneData) => {
            onMessagesChange((prev) => {
              const copy = [...prev];
              const lastIdx = copy.length - 1;
              if (lastIdx >= 0 && copy[lastIdx].role === "assistant") {
                copy[lastIdx] = {
                  ...copy[lastIdx],
                  abstained: doneData.abstained,
                  ambiguity_flagged: doneData.ambiguity_flagged,
                  follow_up_suggestions: doneData.follow_up_suggestions,
                  usage: doneData.usage,
                };
              }
              return copy;
            });
          },
          onError: (err) => {
            setError(err.message);
            onMessagesChange((prev) => prev.filter((m) => m.message_id !== tempBotId));
          },
        },
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach FinBase API.");
      onMessagesChange((prev) => prev.filter((m) => m.message_id !== tempBotId));
    } finally {
      setIsStreaming(false);
    }
  };

  const handleFeedback = async (messageId: string, rating: "up" | "down") => {
    const target = messages.find((m) => m.message_id === messageId);
    if (!target || !target.conversation_id || target.conversation_id === "pending") return;
    try {
      await apiService.submitFeedback({
        message_id: messageId,
        conversation_id: target.conversation_id,
        rating,
      });
      onMessagesChange((prev) =>
        prev.map((m) => (m.message_id === messageId ? { ...m, feedback_rating: rating } : m)),
      );
    } catch {
      // non-blocking
    }
  };

  const handleSaveAnswer = async (msg: MessageRecord) => {
    if (!msg.conversation_id || msg.conversation_id === "pending" || savedIds.has(msg.message_id)) {
      return;
    }
    const msgIdx = messages.findIndex((m) => m.message_id === msg.message_id);
    const prevUser = msgIdx > 0 ? messages[msgIdx - 1] : null;
    try {
      await apiService.saveAnswer({
        message_id: msg.message_id,
        conversation_id: msg.conversation_id,
        question: prevUser?.role === "user" ? prevUser.content : "FinBase Policy Query",
        answer: msg.content,
        citations: msg.citations,
      });
      setSavedIds((prev) => new Set([...prev, msg.message_id]));
    } catch {
      // non-blocking
    }
  };

  const latestAssistant = [...messages].reverse().find((m) => m.role === "assistant");
  const activeCitations = latestAssistant?.citations || [];
  const relatedQuestions =
    latestAssistant && latestAssistant.follow_up_suggestions.length > 0
      ? latestAssistant.follow_up_suggestions
      : RELATED_DEFAULTS;

  return (
    <div className="flex h-full overflow-hidden px-4 py-4 lg:px-6 lg:py-5 gap-5">
      {/* Main chat card */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden rounded-2xl border border-[#E2EAF6] bg-white shadow-[0_6px_22px_rgba(11,29,58,0.04)]">
        {/* Card header */}
        <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0A52CC] text-white text-xs font-bold shadow-sm">
              FB
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-[#0B1D3A] truncate">FinBase AI Assistant</p>
              <p className="flex items-center gap-1.5 text-[11px] text-slate-500">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    health?.llm_configured ? "bg-emerald-500" : "bg-amber-500"
                  }`}
                />
                {health?.llm_configured ? "Online" : "API key missing"}
                {categoryFilter && (
                  <span className="ml-1 rounded-full bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-[#0A52CC]">
                    {categoryFilter}
                  </span>
                )}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onNewConversation}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-[#D4DFEE] bg-white px-3 py-1.5 text-xs font-semibold text-[#0B1D3A] hover:border-[#0A52CC] hover:text-[#0A52CC] transition-colors"
          >
            <PlusCircle className="h-3.5 w-3.5" />
            New Chat
          </button>
        </div>

        {/* Scrollable messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-5 sm:px-6 space-y-5">
          {health && !health.llm_configured && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
              <strong className="font-semibold">LLM API key not configured:</strong> Add{" "}
              <code className="font-mono bg-amber-100 px-1 rounded">
                {health.llm_provider === "openai" ? "OPENAI_API_KEY" : "GEMINI_API_KEY"}
              </code>{" "}
              in <code className="font-mono bg-amber-100 px-1 rounded">backend/.env</code> to enable
              live answers.
            </div>
          )}

          {error && <ErrorBanner message={error} />}

          {messages.length === 0 ? (
            <div className="py-10 text-center max-w-xl mx-auto">
              <div className="mx-auto mb-3.5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF5FF] text-[#0A52CC]">
                <ShieldCheck className="h-6 w-6" />
              </div>
              <h1 className="text-lg font-bold text-[#0B1D3A]">Ask FinBase AI Assistant</h1>
              <p className="mt-1.5 text-xs leading-5 text-slate-500">
                Every answer is retrieved from the six official FinBase policy PDFs with clickable
                section and page citations.
              </p>
              <div className="mt-6 grid gap-2 sm:grid-cols-2 text-left">
                {RELATED_DEFAULTS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => sendMessage(q)}
                    className="flex items-start gap-2 rounded-xl border border-[#E2EAF6] bg-[#F8FAFD] p-3 text-xs text-slate-700 hover:border-[#B4CCF2] hover:bg-[#F0F6FF] transition-colors"
                  >
                    <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0A52CC]" />
                    <span>{q}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <MessageBubble
                key={msg.message_id}
                message={msg}
                onSelectCitation={setSelectedCitation}
                onFeedback={handleFeedback}
                onSaveAnswer={handleSaveAnswer}
                isSaved={savedIds.has(msg.message_id)}
                onFollowUp={isStreaming ? undefined : (q) => sendMessage(q)}
              />
            ))
          )}

          {isStreaming && (
            <div className="flex items-center gap-2 pl-10 text-xs text-slate-500">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[#0A52CC]" />
              Retrieving FinBase policies &amp; generating grounded answer...
            </div>
          )}
        </div>

        {/* Bottom composer */}
        <div className="border-t border-slate-100 bg-white px-4 py-3 sm:px-5">
          <form
            className="flex items-center gap-2 rounded-2xl border border-[#DCE6F5] bg-[#F8FAFD] p-1.5 focus-within:border-[#0A52CC] focus-within:bg-white focus-within:ring-2 focus-within:ring-[#0A52CC]/15"
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
          >
            <label htmlFor="chat-query-input" className="sr-only">
              Ask a financial question
            </label>
            <input
              id="chat-query-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask another question..."
              disabled={isStreaming}
              className="flex-1 bg-transparent px-3 py-2 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:outline-none disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={isStreaming || !input.trim()}
              aria-label="Send message"
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0A52CC] text-white shadow-sm hover:bg-[#083F9E] disabled:bg-slate-300 transition-colors"
            >
              {isStreaming ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </button>
          </form>
        </div>
      </div>

      {/* Right rail: Sources & References + Related Questions (Screenshot 2) */}
      <aside className="hidden w-[290px] shrink-0 xl:flex flex-col gap-4 overflow-y-auto">
        <section className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_6px_20px_rgba(11,29,58,0.03)]">
          <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A] mb-3">
            <FileText className="h-4 w-4 text-[#0A52CC]" />
            Sources &amp; References
          </h2>
          {activeCitations.length === 0 ? (
            <p className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-3 py-5 text-center text-xs text-slate-500">
              Retrieved policy citations for the latest answer will appear here.
            </p>
          ) : (
            <ul className="space-y-2.5">
              {activeCitations.map((cit) => (
                <li key={cit.chunk_id}>
                  <button
                    type="button"
                    onClick={() => setSelectedCitation(cit)}
                    className="flex w-full items-center gap-2.5 rounded-xl border border-[#DCE8FA] bg-[#F2F7FF] p-3 text-left hover:border-[#0A52CC] transition-colors"
                  >
                    <FileText className="h-4 w-4 shrink-0 text-[#0A52CC]" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-bold text-[#0B1D3A]">
                        {cit.document_title}
                      </p>
                      <p className="text-[11px] text-slate-600">
                        Section {cit.section_number}, Page {cit.page_number}
                      </p>
                    </div>
                    <ExternalLink className="h-3.5 w-3.5 shrink-0 text-[#0A52CC]" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_6px_20px_rgba(11,29,58,0.03)]">
          <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A] mb-3">
            <Lightbulb className="h-4 w-4 text-[#0A52CC]" />
            Related Questions
          </h2>
          <ul className="space-y-2">
            {relatedQuestions.map((q) => (
              <li key={q}>
                <button
                  type="button"
                  disabled={isStreaming}
                  onClick={() => sendMessage(q)}
                  className="flex w-full items-center justify-between gap-2 rounded-xl border border-[#E2EAF6] bg-[#F8FAFD] px-3 py-2.5 text-left text-xs font-medium text-[#0B1D3A] hover:border-[#B4CCF2] hover:bg-[#F0F6FF] disabled:opacity-50 transition-colors"
                >
                  <span className="leading-4">{q}</span>
                  <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[#0A52CC]" />
                </button>
              </li>
            ))}
          </ul>
        </section>
      </aside>

      <CitationDrawer citation={selectedCitation} onClose={() => setSelectedCitation(null)} />
    </div>
  );
}
