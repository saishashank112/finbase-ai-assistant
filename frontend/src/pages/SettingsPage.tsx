import type { HealthResponse } from "../types/api";
import { Badge } from "../components/common/UiPrimitives";
import { useAuth } from "../contexts/AuthContext";
import { formatRelativeDate } from "../utils/formatters";

const CATEGORIES = [
  "",
  "Fixed Deposits & Wealth",
  "Payments & UPI",
  "Credit Cards",
  "Savings & Banking",
  "Personal Loans",
  "KYC & Security",
];

interface SettingsPageProps {
  health: HealthResponse | null;
  retrievalStrategy: string;
  onRetrievalStrategyChange: (strategy: string) => void;
  categoryFilter: string;
  onCategoryFilterChange: (category: string) => void;
}

export function SettingsPage({
  health,
  retrievalStrategy,
  onRetrievalStrategyChange,
  categoryFilter,
  onCategoryFilterChange,
}: SettingsPageProps) {
  const { user } = useAuth();

  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-8">
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-[#0B1D3A]">Settings &amp; Profile</h1>
          <p className="mt-1 text-sm text-slate-500">
            View your FinBase account details, adjust query-time retrieval preferences, and inspect active backend configuration.
          </p>
        </div>

        {user && (
          <section className="rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-sm space-y-3">
            <h2 className="text-sm font-semibold text-[#0B1D3A]">My Profile</h2>
            <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
              <div>
                <dt className="text-slate-500">Full Name</dt>
                <dd className="mt-0.5 font-semibold text-[#0B1D3A]">{user.full_name}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Email Address</dt>
                <dd className="mt-0.5 font-semibold text-[#0B1D3A]">{user.email}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Member Since</dt>
                <dd className="mt-0.5 font-semibold text-[#0B1D3A]">
                  {formatRelativeDate(user.created_at)}
                </dd>
              </div>
            </dl>
          </section>
        )}

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h2 className="text-sm font-semibold text-slate-900">Retrieval Controls</h2>
          <div>
            <label
              htmlFor="retrieval-strategy-select"
              className="block text-xs font-medium text-slate-700 mb-1"
            >
              Retrieval Strategy
            </label>
            <select
              id="retrieval-strategy-select"
              value={retrievalStrategy}
              onChange={(e) => onRetrievalStrategyChange(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            >
              <option value="hybrid">Hybrid (Dense + BM25 + RRF — Recommended)</option>
              <option value="dense">Dense Semantic Vector Search Only</option>
              <option value="bm25">BM25 Lexical Keyword Search Only</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="category-filter-select"
              className="block text-xs font-medium text-slate-700 mb-1"
            >
              Knowledge-Base Category Filter
            </label>
            <select
              id="category-filter-select"
              value={categoryFilter}
              onChange={(e) => onCategoryFilterChange(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            >
              {CATEGORIES.map((cat) => (
                <option key={cat || "all"} value={cat}>
                  {cat || "All Six Policy Categories"}
                </option>
              ))}
            </select>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Active Backend Runtime</h2>
          {health ? (
            <dl className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <dt className="text-slate-500">Environment</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.environment}</dd>
              </div>
              <div>
                <dt className="text-slate-500">API Version</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.version}</dd>
              </div>
              <div>
                <dt className="text-slate-500">LLM Provider / Model</dt>
                <dd className="mt-0.5 font-medium text-slate-900 flex items-center gap-1.5">
                  {health.llm_provider} / {health.llm_model}
                  <Badge tone={health.llm_configured ? "emerald" : "amber"}>
                    {health.llm_configured ? "Ready" : "Key Missing"}
                  </Badge>
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Embedding Model</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.embedding_model}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Indexed Canonical Chunks</dt>
                <dd className="mt-0.5 font-medium text-slate-900">{health.indexed_chunks}</dd>
              </div>
              <div>
                <dt className="text-slate-500">Cross-Encoder Reranker</dt>
                <dd className="mt-0.5 font-medium text-slate-900">
                  {health.use_reranker ? "Enabled" : "Disabled"}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-xs text-slate-500">Backend status unavailable.</p>
          )}
        </section>
      </div>
    </div>
  );
}
