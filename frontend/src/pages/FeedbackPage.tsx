import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquare, Star, ThumbsDown, ThumbsUp } from "lucide-react";
import { apiService } from "../services/apiService";
import type { FeedbackItem } from "../types/api";
import { Badge, ErrorBanner, Spinner } from "../components/common/UiPrimitives";
import { formatRelativeDate } from "../utils/formatters";

export function FeedbackPage() {
  const [items, setItems] = useState<FeedbackItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.listFeedback();
      setItems(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load feedback history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const upCount = items.filter((i) => i.rating === "up").length;
  const downCount = items.filter((i) => i.rating === "down").length;

  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-7">
      <div className="mx-auto max-w-[960px] space-y-5">
        <div>
          <h1 className="text-2xl font-bold text-[#0B1D3A]">Your Feedback</h1>
          <p className="mt-1 text-sm text-slate-600">
            Track the helpfulness ratings you have submitted on FinBase AI Assistant responses.
          </p>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)]">
            <p className="text-xs font-medium text-slate-500">Total Ratings</p>
            <p className="mt-1 text-2xl font-bold text-[#0B1D3A] tabular-nums">{items.length}</p>
          </div>
          <div className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)]">
            <p className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500">
              <ThumbsUp className="h-3.5 w-3.5 text-emerald-600" /> Helpful
            </p>
            <p className="mt-1 text-2xl font-bold text-emerald-700 tabular-nums">{upCount}</p>
          </div>
          <div className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)]">
            <p className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500">
              <ThumbsDown className="h-3.5 w-3.5 text-rose-600" /> Needs Improvement
            </p>
            <p className="mt-1 text-2xl font-bold text-rose-700 tabular-nums">{downCount}</p>
          </div>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <Spinner label="Loading feedback history..." />
        ) : items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-14 text-center">
            <Star className="mx-auto h-8 w-8 text-slate-400 mb-3" />
            <h2 className="text-sm font-bold text-[#0B1D3A]">No feedback submitted yet</h2>
            <p className="mt-1 text-xs text-slate-500 max-w-sm mx-auto">
              Use the Helpful / Not Helpful controls below any assistant reply to help measure answer
              quality.
            </p>
            <Link
              to="/ask"
              className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-[#0A52CC] px-4 py-2 text-xs font-semibold text-white hover:bg-[#083F9E]"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Go to Ask FinBase
            </Link>
          </div>
        ) : (
          <ul className="space-y-3">
            {items.map((item) => (
              <li
                key={item.feedback_id}
                className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)]"
              >
                <div className="flex items-center justify-between gap-3">
                  <Badge tone={item.rating === "up" ? "emerald" : "rose"}>
                    {item.rating === "up" ? (
                      <>
                        <ThumbsUp className="h-3 w-3" /> Helpful
                      </>
                    ) : (
                      <>
                        <ThumbsDown className="h-3 w-3" /> Not Helpful
                      </>
                    )}
                  </Badge>
                  <span className="text-[11px] text-slate-400">
                    {formatRelativeDate(item.created_at)}
                  </span>
                </div>
                {item.answer_preview && (
                  <p className="mt-2.5 text-sm text-slate-700 leading-6 line-clamp-3">
                    {item.answer_preview}
                  </p>
                )}
                {item.comment && (
                  <p className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    Note: {item.comment}
                  </p>
                )}
                <div className="mt-3 pt-2.5 border-t border-slate-100">
                  <Link
                    to={`/ask?conversation=${encodeURIComponent(item.conversation_id)}`}
                    className="text-xs font-semibold text-[#0A52CC] hover:underline"
                  >
                    View conversation &rarr;
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
