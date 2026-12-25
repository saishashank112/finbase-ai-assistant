import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bookmark,
  Check,
  ChevronRight,
  Copy,
  MessageSquareText,
  PlusCircle,
  Search,
  Trash2,
} from "lucide-react";
import { apiService } from "../services/apiService";
import type { ConversationSummary, SavedAnswerRecord } from "../types/api";
import { ErrorBanner, Spinner } from "../components/common/UiPrimitives";
import { formatRelativeDate } from "../utils/formatters";

interface ConversationsPageProps {
  onDeletedConversation?: (id: string) => void;
}

export function ConversationsPage({ onDeletedConversation }: ConversationsPageProps) {
  const [tab, setTab] = useState<"conversations" | "saved">("conversations");
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [savedAnswers, setSavedAnswers] = useState<SavedAnswerRecord[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [convs, saved] = await Promise.all([
        apiService.listConversations(),
        apiService.listSavedAnswers(),
      ]);
      setConversations(convs);
      setSavedAnswers(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversations.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDeleteConversation = async (id: string) => {
    try {
      await apiService.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.conversation_id !== id));
      onDeletedConversation?.(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete conversation.");
    }
  };

  const handleDeleteSaved = async (savedId: string) => {
    try {
      await apiService.deleteSavedAnswer(savedId);
      setSavedAnswers((prev) => prev.filter((s) => s.saved_id !== savedId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove saved answer.");
    }
  };

  const handleCopy = async (item: SavedAnswerRecord) => {
    try {
      await navigator.clipboard.writeText(item.answer);
      setCopiedId(item.saved_id);
      setTimeout(() => setCopiedId(null), 1600);
    } catch {
      // clipboard unavailable
    }
  };

  const q = search.trim().toLowerCase();
  const filteredConvs = useMemo(
    () =>
      conversations.filter(
        (c) =>
          !q ||
          c.title.toLowerCase().includes(q) ||
          c.preview.toLowerCase().includes(q),
      ),
    [conversations, q],
  );

  const filteredSaved = useMemo(
    () =>
      savedAnswers.filter(
        (s) =>
          !q ||
          s.question.toLowerCase().includes(q) ||
          s.answer.toLowerCase().includes(q),
      ),
    [savedAnswers, q],
  );

  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-7">
      <div className="mx-auto max-w-[1040px] space-y-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[#0B1D3A]">Conversations &amp; Saved Answers</h1>
            <p className="mt-1 text-sm text-slate-600">
              Review your policy-grounded chat history and bookmarked answers.
            </p>
          </div>
          <Link
            to="/ask"
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-[#0A52CC] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#083F9E] transition-colors"
          >
            <PlusCircle className="h-4 w-4" />
            New Conversation
          </Link>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="inline-flex rounded-xl border border-[#DCE6F5] bg-white p-1">
            <button
              type="button"
              onClick={() => setTab("conversations")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                tab === "conversations"
                  ? "bg-[#0A52CC] text-white"
                  : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              <MessageSquareText className="h-3.5 w-3.5" />
              Conversations ({conversations.length})
            </button>
            <button
              type="button"
              onClick={() => setTab("saved")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                tab === "saved"
                  ? "bg-[#0A52CC] text-white"
                  : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              <Bookmark className="h-3.5 w-3.5" />
              Saved Answers ({savedAnswers.length})
            </button>
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <label htmlFor="conv-search" className="sr-only">
              Filter conversations or saved answers
            </label>
            <input
              id="conv-search"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search history..."
              className="w-full rounded-xl border border-[#DCE6F5] bg-white py-2 pl-9 pr-3 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:border-[#0A52CC] focus:outline-none focus:ring-2 focus:ring-[#0A52CC]/15"
            />
          </div>
        </div>

        {error && <ErrorBanner message={error} onRetry={loadData} />}

        {loading ? (
          <Spinner label="Loading your history..." />
        ) : tab === "conversations" ? (
          filteredConvs.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-14 text-center">
              <MessageSquareText className="mx-auto h-8 w-8 text-slate-400 mb-3" />
              <h2 className="text-sm font-bold text-[#0B1D3A]">
                {conversations.length === 0 ? "No conversations yet" : "No matching conversations"}
              </h2>
              <p className="mt-1 text-xs text-slate-500 max-w-sm mx-auto">
                {conversations.length === 0
                  ? "Start a conversation with FinBase AI Assistant to see it saved here."
                  : "Try a different search phrase."}
              </p>
              {conversations.length === 0 && (
                <Link
                  to="/ask"
                  className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-[#0A52CC] px-4 py-2 text-xs font-semibold text-white hover:bg-[#083F9E]"
                >
                  Ask a Question
                </Link>
              )}
            </div>
          ) : (
            <ul className="space-y-3">
              {filteredConvs.map((conv) => (
                <li
                  key={conv.conversation_id}
                  className="group flex items-center gap-3 rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)] hover:border-[#B4CCF2] transition-colors"
                >
                  <Link
                    to={`/ask?conversation=${encodeURIComponent(conv.conversation_id)}`}
                    className="flex min-w-0 flex-1 items-center gap-3.5"
                  >
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EEF5FF] text-[#0A52CC]">
                      <MessageSquareText className="h-5 w-5" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-bold text-[#0B1D3A] group-hover:text-[#0A52CC]">
                        {conv.title}
                      </p>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {conv.preview || "Open conversation"}
                      </p>
                      <p className="mt-1 text-[11px] text-slate-400">
                        {conv.message_count} messages &middot; Updated{" "}
                        {formatRelativeDate(conv.updated_at)}
                      </p>
                    </div>
                    <ChevronRight className="h-4 w-4 shrink-0 text-slate-400 group-hover:text-[#0A52CC]" />
                  </Link>
                  <button
                    type="button"
                    onClick={() => handleDeleteConversation(conv.conversation_id)}
                    aria-label={`Delete conversation ${conv.title}`}
                    className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 transition-colors"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )
        ) : filteredSaved.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-14 text-center">
            <Bookmark className="mx-auto h-8 w-8 text-slate-400 mb-3" />
            <h2 className="text-sm font-bold text-[#0B1D3A]">
              {savedAnswers.length === 0 ? "No saved answers yet" : "No matching saved answers"}
            </h2>
            <p className="mt-1 text-xs text-slate-500 max-w-sm mx-auto">
              {savedAnswers.length === 0
                ? "Click Save on any assistant response in Ask FinBase to bookmark it here."
                : "Try a different search phrase."}
            </p>
          </div>
        ) : (
          <ul className="space-y-3">
            {filteredSaved.map((item) => (
              <li
                key={item.saved_id}
                className="rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_4px_16px_rgba(11,29,58,0.03)]"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-[#0B1D3A]">{item.question}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      Saved {formatRelativeDate(item.created_at)}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleCopy(item)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                    >
                      {copiedId === item.saved_id ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-emerald-600" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" />
                          Copy
                        </>
                      )}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteSaved(item.saved_id)}
                      aria-label="Remove saved answer"
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
                <p className="mt-3 text-sm leading-6 text-slate-700 whitespace-pre-wrap">
                  {item.answer}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                  <Link
                    to={`/ask?conversation=${encodeURIComponent(item.conversation_id)}`}
                    className="text-xs font-semibold text-[#0A52CC] hover:underline"
                  >
                    Open source conversation &rarr;
                  </Link>
                  {item.citations.length > 0 && (
                    <span className="text-[11px] text-slate-500">
                      &middot; {item.citations.length}{" "}
                      {item.citations.length === 1 ? "citation" : "citations"}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
