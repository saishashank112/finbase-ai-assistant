import { useEffect, useState } from "react";
import { BarChart3, CheckCircle2, Clock, Info } from "lucide-react";
import { apiService } from "../services/apiService";
import type { EvaluationRunListItem, EvaluationRunResult } from "../types/api";
import { Badge, ErrorBanner, Spinner } from "../components/common/UiPrimitives";
import { formatCost, formatMs, formatPercent, formatRelativeDate } from "../utils/formatters";

export function EvaluationPage() {
  const [latest, setLatest] = useState<EvaluationRunResult | null>(null);
  const [runs, setRuns] = useState<EvaluationRunListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [latestRes, runsRes] = await Promise.all([
        apiService.getLatestEvaluation(),
        apiService.listEvaluationRuns(),
      ]);
      setLatest(latestRes);
      setRuns(runsRes);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "No evaluation run found yet. Run scripts/evaluate_rag.py to generate real metrics.",
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <Spinner label="Loading evaluation results..." />;
  if (error || !latest) {
    return (
      <div className="p-6 max-w-5xl mx-auto">
        <ErrorBanner message={error || "No evaluation results recorded yet."} onRetry={load} />
      </div>
    );
  }

  const s = latest.summary;
  const kpis = [
    { label: "Dataset Size", value: `${s.evaluated_count} / ${s.dataset_size}` },
    { label: "Recall@3", value: formatPercent(s.recall_at_3) },
    { label: "Recall@5", value: formatPercent(s.recall_at_5) },
    { label: "Precision@3", value: formatPercent(s.precision_at_3) },
    { label: "MRR", value: s.mrr !== null ? s.mrr.toFixed(3) : "—" },
    { label: "Answer Correctness", value: formatPercent(s.answer_correctness) },
    { label: "Groundedness", value: formatPercent(s.groundedness) },
    { label: "Citation Accuracy", value: formatPercent(s.citation_accuracy) },
    { label: "Abstention Accuracy", value: formatPercent(s.abstention_accuracy) },
    { label: "Avg Retrieval Latency", value: formatMs(s.avg_retrieval_latency_ms) },
  ];

  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-8">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900">
              RAG Evaluation Dashboard
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Real measured metrics from saved evaluation runs (zero fabricated scores).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="blue">
              <BarChart3 className="h-3 w-3" />
              {s.retrieval_strategy}
            </Badge>
            <Badge tone={s.mode === "full" ? "emerald" : "amber"}>mode: {s.mode}</Badge>
            <Badge tone="neutral">
              <Clock className="h-3 w-3" />
              {formatRelativeDate(latest.created_at)}
            </Badge>
          </div>
        </div>

        {latest.notes.length > 0 && (
          <div className="flex items-start gap-2.5 rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-xs text-blue-900">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
            <div className="space-y-1">
              {latest.notes.map((n, i) => (
                <p key={i}>{n}</p>
              ))}
            </div>
          </div>
        )}

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {kpis.map((k) => (
            <div key={k.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-[11px] font-medium text-slate-500">{k.label}</p>
              <p className="mt-1.5 text-xl font-bold tabular-nums text-slate-900">{k.value}</p>
            </div>
          ))}
        </div>

        {/* Category breakdown */}
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3.5">
            <h2 id="eval-cat-caption" className="text-sm font-semibold text-slate-900">
              Performance by Question Category
            </h2>
          </div>
          <div tabIndex={0} role="region" aria-labelledby="eval-cat-caption" className="table-scroll-region">
            <table className="w-full min-w-[640px] border-separate border-spacing-0 text-left text-xs">
              <thead className="sticky top-0 bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-4 py-2.5 font-semibold border-b border-slate-200">Category</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Recall@3</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Recall@5</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">MRR</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Correctness</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Groundedness</th>
                  <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Abstention</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(latest.by_category).map(([cat, metrics]) => (
                  <tr key={cat} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 border-b border-slate-100 font-medium text-slate-900 capitalize">
                      {cat.replace(/_/g, " ")}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {formatPercent(metrics.recall_at_3)}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {formatPercent(metrics.recall_at_5)}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {metrics.mrr !== undefined && metrics.mrr !== null
                        ? metrics.mrr.toFixed(3)
                        : "—"}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {formatPercent(metrics.answer_correctness)}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {formatPercent(metrics.groundedness)}
                    </td>
                    <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                      {formatPercent(metrics.abstention_accuracy)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Saved runs history */}
        {runs.length > 0 && (
          <section className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-3.5">
              <h2 id="eval-runs-caption" className="text-sm font-semibold text-slate-900">
                Recorded Evaluation Runs ({runs.length})
              </h2>
            </div>
            <div tabIndex={0} role="region" aria-labelledby="eval-runs-caption" className="table-scroll-region">
              <table className="w-full min-w-[640px] border-separate border-spacing-0 text-left text-xs">
                <thead className="sticky top-0 bg-slate-50 text-slate-600">
                  <tr>
                    <th className="px-4 py-2.5 font-semibold border-b border-slate-200">Run ID</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Strategy</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Mode</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">R@5</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">MRR</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">P95 Latency</th>
                    <th className="px-3 py-2.5 font-semibold border-b border-slate-200">Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((r) => (
                    <tr key={r.run_id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 border-b border-slate-100 font-mono text-[11px] text-slate-700">
                        {r.run_id}
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100">
                        {r.summary.retrieval_strategy}
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100">
                        <Badge tone={r.mode === "full" ? "emerald" : "neutral"}>
                          <CheckCircle2 className="h-3 w-3" />
                          {r.mode}
                        </Badge>
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                        {formatPercent(r.summary.recall_at_5)}
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                        {r.summary.mrr !== null ? r.summary.mrr.toFixed(3) : "—"}
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                        {formatMs(r.summary.p95_retrieval_latency_ms)}
                      </td>
                      <td className="px-3 py-2.5 border-b border-slate-100 tabular-nums">
                        {formatCost(r.summary.estimated_cost_usd)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
