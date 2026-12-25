import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertTriangle,
  Bookmark,
  Check,
  Copy,
  FileText,
  ShieldCheck,
  ShieldAlert,
  ThumbsDown,
  ThumbsUp,
  User,
} from "lucide-react";
import type { Citation, MessageRecord } from "../../types/api";
import { formatMs } from "../../utils/formatters";
import { Badge } from "../common/UiPrimitives";

interface MessageBubbleProps {
  message: MessageRecord;
  onSelectCitation: (citation: Citation) => void;
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
  onSaveAnswer?: (message: MessageRecord) => void;
  isSaved?: boolean;
  onFollowUp?: (question: string) => void;
}

export function MessageBubble({
  message,
  onSelectCitation,
  onFeedback,
  onSaveAnswer,
  isSaved = false,
  onFollowUp,
}: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // clipboard unavailable
    }
  };

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="flex max-w-[82%] items-start gap-2.5">
          <div className="rounded-2xl rounded-tr-sm bg-blue-600 px-4 py-2.5 text-sm leading-6 text-white shadow-sm">
            {message.content}
          </div>
          <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
            <User className="h-3.5 w-3.5" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-3">
      <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-50 border border-blue-200 text-blue-700 font-semibold text-xs">
        FB
      </div>
      <div className="min-w-0 flex-1 max-w-[90%] space-y-2.5">
        <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3.5 shadow-sm">
          <div className="mb-2 flex flex-wrap items-center gap-1.5">
            {message.abstained ? (
              <Badge tone="amber">
                <ShieldAlert className="h-3 w-3" />
                Unavailable in Knowledge Base
              </Badge>
            ) : (
              <Badge tone="emerald">
                <ShieldCheck className="h-3 w-3" />
                Grounded in FinBase Docs
              </Badge>
            )}
            {message.ambiguity_flagged && (
              <Badge tone="rose">
                <AlertTriangle className="h-3 w-3" />
                Source Conflict / Ambiguity Flagged
              </Badge>
            )}
          </div>

          <div className="finbase-prose">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content || "…"}</ReactMarkdown>
          </div>

          {message.citations.length > 0 && (
            <div className="mt-3.5 border-t border-slate-100 pt-3">
              <p className="mb-2 text-[11px] font-semibold text-slate-500">
                Sources ({message.citations.length})
              </p>
              <div className="flex flex-wrap gap-2">
                {message.citations.map((cit) => (
                  <button
                    key={cit.chunk_id}
                    type="button"
                    onClick={() => onSelectCitation(cit)}
                    className="group inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-left text-xs text-slate-700 hover:border-blue-300 hover:bg-blue-50 hover:text-blue-800 transition-colors"
                  >
                    <FileText className="h-3.5 w-3.5 text-blue-600 shrink-0" />
                    <span className="font-semibold text-blue-700">{cit.citation_id}</span>
                    <span className="truncate max-w-[200px]">{cit.document_category}</span>
                    <span className="text-slate-400">
                      Sec {cit.section_number} &middot; p.{cit.page_number}
                    </span>
                    {cit.data_quality_flags.length > 0 && (
                      <AlertTriangle
                        className="h-3 w-3 text-amber-500 shrink-0"
                        aria-label="Source quality flag"
                      />
                    )}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] text-slate-500 hover:bg-slate-100 hover:text-slate-800 transition-colors"
                aria-label="Copy answer"
              >
                {copied ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
                {copied ? "Copied" : "Copy"}
              </button>
              {onSaveAnswer && (
                <button
                  type="button"
                  onClick={() => onSaveAnswer(message)}
                  aria-label={isSaved ? "Saved answer" : "Save answer"}
                  className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] transition-colors ${
                    isSaved
                      ? "bg-blue-50 text-[#0A52CC] font-semibold"
                      : "text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                  }`}
                >
                  <Bookmark className={`h-3 w-3 ${isSaved ? "fill-current" : ""}`} />
                  {isSaved ? "Saved" : "Save"}
                </button>
              )}
              {onFeedback && (
                <>
                  <button
                    type="button"
                    onClick={() => onFeedback(message.message_id, "up")}
                    aria-label="Helpful answer"
                    className={`rounded-md p-1.5 transition-colors ${
                      message.feedback_rating === "up"
                        ? "bg-emerald-50 text-emerald-700"
                        : "text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    }`}
                  >
                    <ThumbsUp className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onFeedback(message.message_id, "down")}
                    aria-label="Unhelpful answer"
                    className={`rounded-md p-1.5 transition-colors ${
                      message.feedback_rating === "down"
                        ? "bg-rose-50 text-rose-700"
                        : "text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    }`}
                  >
                    <ThumbsDown className="h-3 w-3" />
                  </button>
                </>
              )}
            </div>
            {message.usage && (
              <div className="text-[11px] text-slate-400 tabular-nums">
                {formatMs(message.usage.total_latency_ms)}
                {message.usage.retrieval_latency_ms > 0
                  ? ` (ret ${formatMs(message.usage.retrieval_latency_ms)})`
                  : ""}
                {message.usage.total_tokens > 0 ? ` · ${message.usage.total_tokens} tok` : ""}
              </div>
            )}
          </div>
        </div>

        {onFollowUp && message.follow_up_suggestions.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pl-1">
            {message.follow_up_suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => onFollowUp(suggestion)}
                className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-600 hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 transition-colors"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
