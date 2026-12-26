import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BadgeIndianRupee,
  BarChart3,
  Bookmark,
  ChevronRight,
  Clock,
  Coins,
  CreditCard,
  ExternalLink,
  FileText,
  Landmark,
  Layers,
  MessageSquare,
  MessageSquareText,
  Send,
  ShieldCheck,
  Smartphone,
} from "lucide-react";
import type {
  ConversationSummary,
  DocumentRecord,
  UserActivitySummary,
} from "../../types/api";
import { formatMs, formatRelativeDate } from "../../utils/formatters";

export const FINBASE_CATEGORIES = [
  {
    title: "Savings & Banking",
    filter: "Savings & Banking",
    icon: Landmark,
    description: "Zero-balance terms, tiered interest slabs, transfers & ATM limits",
    example: "What is the minimum balance for a FinBase Digital Savings Account?",
  },
  {
    title: "Fixed Deposits & Wealth",
    filter: "Fixed Deposits & Wealth",
    icon: Coins,
    description: "FD interest rates, TDS / Form 15G & 15H, SIPs, and Digital Gold",
    example: "What is the FD interest rate for senior citizens on a 1 year tenure?",
  },
  {
    title: "Credit Cards",
    filter: "Credit Cards",
    icon: CreditCard,
    description: "Neo, Luxe & Metal fees, lounge access, MAD, and forex markup",
    example: "Compare annual fees and forex markup on Neo, Luxe, and Metal cards.",
  },
  {
    title: "Personal Loans",
    filter: "Personal Loans",
    icon: BadgeIndianRupee,
    description: "Eligibility, CIBIL rules, loan slabs, prepayment & foreclosure",
    example: "What is the foreclosure charge before and after 24 months?",
  },
  {
    title: "Payments & UPI",
    filter: "Payments & UPI",
    icon: Smartphone,
    description: "Daily UPI limits, PIN reset cooling period, SLAs & disputes",
    example: "What is the daily UPI limit and auto-reversal SLA?",
  },
  {
    title: "KYC & Security",
    filter: "KYC & Security",
    icon: ShieldCheck,
    description: "Min vs Full Video KYC, OVDs, dormancy & zero-liability fraud rules",
    example: "What documents are required for Video KYC verification?",
  },
];

export function WelcomeSection({
  userName,
  activity,
}: {
  userName: string;
  activity: UserActivitySummary;
}) {
  const lastActivityLabel = activity.last_activity_at
    ? formatRelativeDate(activity.last_activity_at)
    : "No activity yet";

  const stats = [
    {
      label: "Total Queries",
      value: String(activity.total_queries),
      icon: MessageSquareText,
    },
    {
      label: "Saved Answers",
      value: String(activity.saved_answers_count),
      icon: Bookmark,
    },
    {
      label: "Last Activity",
      value: lastActivityLabel,
      icon: Clock,
      compact: true,
    },
  ];

  const heading =
    !userName || userName.toLowerCase() === "guest"
      ? "Welcome to FinBase"
      : `Welcome, ${userName}`;

  return (
    <div className="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#0B1D3A] sm:text-[28px]">
          {heading}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Get instant, policy-based answers to your FinBase queries.
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        {stats.map(({ label, value, icon: Icon, compact }) => (
          <div
            key={label}
            className="flex items-center gap-3 rounded-2xl border border-[#E2EAF6] bg-white px-4 py-3 shadow-[0_4px_16px_rgba(11,29,58,0.03)]"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EEF5FF] text-[#0A52CC]">
              <Icon className="h-[18px] w-[18px]" />
            </div>
            <div className="min-w-0">
              <p
                className={`font-bold text-[#0B1D3A] tabular-nums truncate ${
                  compact ? "text-sm" : "text-lg leading-tight"
                }`}
              >
                {value}
              </p>
              <p className="text-[11px] font-medium text-slate-500 whitespace-nowrap">{label}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ServiceCategoryGrid() {
  return (
    <div className="grid grid-cols-2 gap-3.5 sm:grid-cols-3 xl:grid-cols-6">
      {FINBASE_CATEGORIES.map(({ title, filter, icon: Icon }, idx) => (
        <Link
          key={title}
          to={`/ask?category=${encodeURIComponent(filter)}`}
          className={`group relative flex flex-col items-center justify-between rounded-2xl border px-3 py-5 text-center shadow-[0_4px_18px_rgba(11,29,58,0.03)] transition-all hover:border-[#B4CCF2] hover:shadow-[0_8px_24px_rgba(10,82,204,0.09)] ${
            idx === 0
              ? "border-[#C7DDFB] bg-[#F2F7FF]"
              : "border-[#E2EAF6] bg-white"
          }`}
        >
          <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-xl bg-[#EEF5FF] text-[#0A52CC] group-hover:bg-[#0A52CC] group-hover:text-white transition-colors">
            <Icon className="h-5 w-5" />
          </div>
          <span className="text-[13px] font-bold text-[#0B1D3A] leading-snug">{title}</span>
          <ArrowRight className="mt-2 h-3.5 w-3.5 self-end text-[#1565D8] transition-transform group-hover:translate-x-0.5" />
        </Link>
      ))}
    </div>
  );
}

export function AskFinBaseCard() {
  const [question, setQuestion] = useState("");
  const [validationMsg, setValidationMsg] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      setValidationMsg("Please enter a question to ask FinBase AI Assistant.");
      return;
    }
    setValidationMsg(null);
    navigate(`/ask?q=${encodeURIComponent(trimmed)}`);
  };

  return (
    <section
      className="relative overflow-hidden rounded-3xl border border-[#CFE1FA] px-6 py-7 sm:px-9"
      style={{
        background: "linear-gradient(110deg, #E2EEFF 0%, #EEF5FF 55%, #DCEBFE 100%)",
      }}
    >
      <div className="flex flex-col items-center gap-6 md:flex-row">
        {/* Clean document graphic echoing screenshot */}
        <div
          className="hidden md:flex h-24 w-24 shrink-0 items-center justify-center rounded-2xl border border-white/80 bg-white/85 shadow-sm"
          aria-hidden="true"
        >
          <div className="w-12 space-y-2">
            <div className="h-1.5 w-8 rounded-full bg-[#0A52CC]" />
            <div className="h-1.5 w-12 rounded-full bg-[#BFD5F5]" />
            <div className="h-1.5 w-10 rounded-full bg-[#BFD5F5]" />
            <div className="h-1.5 w-11 rounded-full bg-[#D7E5FB]" />
          </div>
        </div>

        <div className="w-full flex-1">
          <h2 className="text-xl font-bold text-[#0B1D3A] sm:text-2xl">
            Ask FinBase AI Assistant
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Get accurate answers from our official policies and documents.
          </p>

          <form onSubmit={handleSubmit} className="mt-4 flex items-center gap-2 rounded-2xl border border-[#C6DAF7] bg-white p-1.5 shadow-sm focus-within:border-[#0A52CC] focus-within:ring-2 focus-within:ring-[#0A52CC]/15">
            <label htmlFor="dashboard-ask-input" className="sr-only">
              Ask FinBase AI Assistant
            </label>
            <input
              id="dashboard-ask-input"
              type="text"
              value={question}
              onChange={(e) => {
                setQuestion(e.target.value);
                if (validationMsg) setValidationMsg(null);
              }}
              placeholder="Ask a question (e.g., What is the UPI daily limit?)"
              className="flex-1 bg-transparent px-3.5 py-2 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:outline-none"
            />
            <button
              type="submit"
              aria-label="Send question to FinBase AI Assistant"
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#0A52CC] text-white shadow-sm hover:bg-[#083F9E] transition-colors"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>

          {validationMsg && (
            <p role="alert" className="mt-1.5 text-xs font-medium text-rose-600">
              {validationMsg}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}

export function RecentConversationsCard({
  conversations,
}: {
  conversations: ConversationSummary[];
}) {
  return (
    <section className="flex flex-col rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_4px_18px_rgba(11,29,58,0.03)]">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A]">
          <MessageSquare className="h-4 w-4 text-[#0A52CC]" />
          Recent Conversations
        </h2>
        <Link
          to="/conversations"
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#0A52CC] hover:underline"
        >
          View All <ArrowRight className="h-3 w-3" />
        </Link>
      </div>

      {conversations.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-8 text-center">
          <MessageSquareText className="h-6 w-6 text-slate-400 mb-2" />
          <p className="text-xs font-semibold text-slate-700">No conversations yet</p>
          <p className="mt-1 text-[11px] text-slate-500">
            Ask a question above to start your first policy-grounded chat.
          </p>
        </div>
      ) : (
        <ul className="space-y-2">
          {conversations.slice(0, 4).map((conv) => (
            <li key={conv.conversation_id}>
              <Link
                to={`/ask?conversation=${encodeURIComponent(conv.conversation_id)}`}
                className="flex items-center gap-3 rounded-xl border border-slate-100 bg-[#F8FAFD] px-3 py-2.5 hover:border-[#BFD5F5] hover:bg-[#F0F6FF] transition-colors"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white text-[#0A52CC] shadow-sm">
                  <MessageSquareText className="h-4 w-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-semibold text-[#0B1D3A]">{conv.title}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {formatRelativeDate(conv.updated_at)}
                  </p>
                </div>
                <ChevronRight className="h-4 w-4 shrink-0 text-slate-400" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function KnowledgeBasePreviewCard({ documents }: { documents: DocumentRecord[] }) {
  return (
    <section className="flex flex-col rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_4px_18px_rgba(11,29,58,0.03)]">
      <div className="mb-4 flex items-center justify-between gap-2">
        <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A]">
          <Layers className="h-4 w-4 text-[#0A52CC]" />
          Knowledge Base
        </h2>
        <Link
          to="/knowledge-base"
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#0A52CC] hover:underline"
        >
          View All <ArrowRight className="h-3 w-3" />
        </Link>
      </div>

      {documents.length === 0 ? (
        <div className="flex flex-1 items-center justify-center rounded-xl border border-dashed border-slate-200 py-8 text-xs text-slate-500">
          No documents ingested yet.
        </div>
      ) : (
        <ul className="space-y-2.5">
          {documents.slice(0, 3).map((doc) => (
            <li key={doc.filename}>
              <Link
                to={`/knowledge-base?doc=${encodeURIComponent(doc.filename)}`}
                className="flex items-center gap-3 rounded-xl border border-slate-100 bg-[#F8FAFD] px-3 py-2.5 hover:border-[#BFD5F5] hover:bg-[#F0F6FF] transition-colors"
              >
                <span className="flex h-9 w-8 shrink-0 items-center justify-center rounded-lg bg-rose-500 text-[9px] font-bold text-white shadow-sm">
                  PDF
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-semibold text-[#0B1D3A]">
                    {doc.document_title}
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {doc.page_count} pages &middot; {doc.document_category}
                  </p>
                </div>
                <ExternalLink className="h-3.5 w-3.5 shrink-0 text-[#0A52CC]" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function ActivityOverviewCard({ activity }: { activity: UserActivitySummary }) {
  const maxVal = Math.max(1, ...activity.daily_activity.map((p) => p.queries));

  return (
    <section className="flex flex-col rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_4px_18px_rgba(11,29,58,0.03)]">
      <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A] mb-4">
        <BarChart3 className="h-4 w-4 text-[#0A52CC]" />
        Your Activity
      </h2>

      {/* Honest 7-day bar chart built strictly from real DB timestamps */}
      <div
        className="flex h-20 items-end gap-2 rounded-xl bg-[#F5F9FF] px-3 pb-2.5 pt-4 mb-4"
        aria-label="Queries per day over the past 7 days"
      >
        {activity.daily_activity.map((pt, idx) => {
          const pct = pt.queries > 0 ? Math.max(18, Math.round((pt.queries / maxVal) * 100)) : 8;
          const isToday = idx === activity.daily_activity.length - 1;
          return (
            <div key={pt.date} className="flex flex-1 flex-col items-center gap-1 h-full justify-end">
              <div
                title={`${pt.date}: ${pt.queries} queries`}
                style={{ height: `${pct}%` }}
                className={`w-full max-w-[18px] rounded-t-md transition-all ${
                  pt.queries === 0
                    ? "bg-[#DCE7F9]"
                    : isToday
                    ? "bg-[#0A52CC]"
                    : "bg-[#4A89EB]"
                }`}
              />
            </div>
          );
        })}
      </div>

      <dl className="space-y-3 text-xs">
        <div className="flex items-center justify-between gap-2">
          <dt className="inline-flex items-center gap-2 text-slate-600">
            <MessageSquareText className="h-3.5 w-3.5 text-slate-500" />
            Queries this week
          </dt>
          <dd className="font-bold text-[#0B1D3A] tabular-nums">{activity.queries_this_week}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="inline-flex items-center gap-2 text-slate-600">
            <FileText className="h-3.5 w-3.5 text-slate-500" />
            Documents accessed
          </dt>
          <dd className="font-bold text-[#0B1D3A] tabular-nums">
            {activity.documents_accessed_count}
          </dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="inline-flex items-center gap-2 text-slate-600">
            <Clock className="h-3.5 w-3.5 text-slate-500" />
            Avg. response time
          </dt>
          <dd className="font-bold text-[#0B1D3A] tabular-nums">
            {activity.avg_response_time_ms !== null
              ? formatMs(activity.avg_response_time_ms)
              : "—"}
          </dd>
        </div>
      </dl>
    </section>
  );
}
