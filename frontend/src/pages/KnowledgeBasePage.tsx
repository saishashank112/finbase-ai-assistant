import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Clock,
  Download,
  Eye,
  FileText,
  FolderOpen,
  Layers,
  Search,
} from "lucide-react";
import { apiService } from "../services/apiService";
import type {
  DocumentRecord,
  KnowledgeBaseStatus,
  QualityReportResponse,
} from "../types/api";
import { Badge, ErrorBanner, Spinner } from "../components/common/UiPrimitives";
import { severityBadgeClass } from "../utils/formatters";

export function KnowledgeBasePage() {
  const [searchParams] = useSearchParams();
  const [status, setStatus] = useState<KnowledgeBaseStatus | null>(null);
  const [docs, setDocs] = useState<DocumentRecord[]>([]);
  const [quality, setQuality] = useState<QualityReportResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [categoryFilter, setCategoryFilter] = useState(searchParams.get("category") || "All");
  const [sortBy, setSortBy] = useState<"title" | "pages" | "chunks">("title");
  const [tab, setTab] = useState<"documents" | "audit">("documents");

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, d, q] = await Promise.all([
        apiService.getKbStatus(),
        apiService.listDocuments(),
        apiService.getQualityReport(),
      ]);
      setStatus(s);
      setDocs(d);
      setQuality(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load knowledge-base status.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q !== null) setQuery(q);
    const cat = searchParams.get("category");
    if (cat !== null) setCategoryFilter(cat || "All");
    const docParam = searchParams.get("doc");
    if (docParam) setQuery(docParam);
  }, [searchParams]);

  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const d of docs) {
      counts[d.document_category] = (counts[d.document_category] || 0) + 1;
    }
    return counts;
  }, [docs]);

  const filteredDocs = useMemo(() => {
    const q = query.trim().toLowerCase();
    return docs
      .filter((d) => {
        if (categoryFilter !== "All" && d.document_category !== categoryFilter) return false;
        if (!q) return true;
        return (
          d.document_title.toLowerCase().includes(q) ||
          d.document_category.toLowerCase().includes(q) ||
          d.document_code.toLowerCase().includes(q) ||
          d.filename.toLowerCase().includes(q)
        );
      })
      .sort((a, b) => {
        if (sortBy === "pages") return b.page_count - a.page_count;
        if (sortBy === "chunks") return b.canonical_chunks_count - a.canonical_chunks_count;
        return a.document_title.localeCompare(b.document_title);
      });
  }, [docs, query, categoryFilter, sortBy]);

  if (loading) return <Spinner label="Loading official FinBase documents..." />;
  if (error) {
    return (
      <div className="p-6 max-w-5xl mx-auto">
        <ErrorBanner message={error} onRetry={load} />
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto px-4 py-5 lg:px-7">
      <div className="mx-auto max-w-[1220px] space-y-5">
        {/* Header Banner (Screenshot 3) */}
        <section
          className="flex items-center justify-between gap-4 rounded-2xl border border-[#DCE8FA] px-6 py-5"
          style={{
            background: "linear-gradient(105deg, #EEF5FF 0%, #E1EEFF 60%, #F4F8FF 100%)",
          }}
        >
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-white text-[#0A52CC] shadow-sm">
              <Layers className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#0B1D3A]">Knowledge Base</h1>
              <p className="mt-0.5 text-sm text-slate-600">
                Explore FinBase&apos;s official policy PDFs, ingestion audit, and source anomaly report.
              </p>
            </div>
          </div>
        </section>

        {/* Search & filter controls */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search documents, e.g., UPI, credit card, loan policy..."
              aria-label="Search knowledge base documents"
              className="w-full rounded-xl border border-[#DCE6F5] bg-white py-2.5 pl-10 pr-4 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:border-[#0A52CC] focus:outline-none focus:ring-2 focus:ring-[#0A52CC]/15"
            />
          </div>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            aria-label="Filter by category"
            className="rounded-xl border border-[#DCE6F5] bg-white px-3.5 py-2.5 text-sm text-[#0B1D3A] focus:border-[#0A52CC] focus:outline-none"
          >
            <option value="All">All Categories</option>
            {Object.keys(categoryCounts).map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "title" | "pages" | "chunks")}
            aria-label="Sort documents"
            className="rounded-xl border border-[#DCE6F5] bg-white px-3.5 py-2.5 text-sm text-[#0B1D3A] focus:border-[#0A52CC] focus:outline-none"
          >
            <option value="title">Sort: Title</option>
            <option value="pages">Sort: Pages</option>
            <option value="chunks">Sort: Chunks</option>
          </select>
        </div>

        {/* Tabs */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setTab("documents")}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition-colors ${
              tab === "documents"
                ? "bg-[#0A52CC] text-white shadow-sm"
                : "border border-[#DCE6F5] bg-white text-[#0B1D3A] hover:bg-[#F0F6FF]"
            }`}
          >
            All Documents ({docs.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("audit")}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition-colors ${
              tab === "audit"
                ? "bg-[#0A52CC] text-white shadow-sm"
                : "border border-[#DCE6F5] bg-white text-[#0B1D3A] hover:bg-[#F0F6FF]"
            }`}
          >
            Data Quality Audit ({quality?.anomalies.length || 0} Anomalies)
          </button>
        </div>

        <div className="grid gap-5 lg:grid-cols-12">
          {/* Main list */}
          <div className="lg:col-span-8 space-y-3">
            {tab === "documents" ? (
              filteredDocs.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-12 text-center text-sm text-slate-500">
                  No documents match your search criteria.
                </div>
              ) : (
                filteredDocs.map((doc) => (
                  <article
                    key={doc.filename}
                    className="flex flex-col gap-4 rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)] sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="flex items-start gap-3.5 min-w-0">
                      <span className="flex h-12 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-500 text-[10px] font-bold text-white shadow-sm">
                        PDF
                      </span>
                      <div className="min-w-0">
                        <h2 className="text-sm font-bold text-[#0B1D3A] leading-snug">
                          {doc.document_title}
                        </h2>
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                          <Badge tone="blue">{doc.document_category}</Badge>
                          <Badge tone="neutral">{doc.document_code}</Badge>
                        </div>
                        <p className="mt-1.5 text-[11px] text-slate-500">
                          {doc.page_count} pages &middot; {doc.canonical_chunks_count} canonical
                          chunks &middot; {doc.duplicate_chunks_count} duplicates clustered &middot;
                          Effective {doc.effective_date}
                        </p>
                        {doc.missing_toc_sections.length > 0 && (
                          <p className="mt-1 text-[11px] text-amber-700 inline-flex items-center gap-1">
                            <AlertTriangle className="h-3 w-3 shrink-0" />
                            Missing ToC sections: {doc.missing_toc_sections.join(", ")}
                          </p>
                        )}
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      <a
                        href={apiService.getDocumentUrl(doc.filename, true)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4DFEE] bg-white px-3 py-2 text-xs font-semibold text-[#0B1D3A] hover:border-[#0A52CC] hover:text-[#0A52CC] transition-colors"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        View
                      </a>
                      <a
                        href={apiService.getDocumentUrl(doc.filename, false)}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4DFEE] bg-white px-3 py-2 text-xs font-semibold text-[#0B1D3A] hover:border-[#0A52CC] hover:text-[#0A52CC] transition-colors"
                      >
                        <Download className="h-3.5 w-3.5" />
                        Download
                      </a>
                    </div>
                  </article>
                ))
              )
            ) : (
              <section className="rounded-2xl border border-[#E2EAF6] bg-white shadow-sm overflow-hidden">
                <div className="border-b border-slate-100 px-5 py-3.5">
                  <h2 className="text-sm font-bold text-[#0B1D3A]">
                    Flagged Source Anomalies (Retained Verbatim, Never Silently Altered)
                  </h2>
                </div>
                {quality && quality.anomalies.length > 0 ? (
                  <ul className="divide-y divide-slate-100">
                    {quality.anomalies.map((item, idx) => (
                      <li key={`${item.code}-${idx}`} className="px-5 py-3.5 text-xs">
                        <div className="flex flex-wrap items-center gap-2 mb-1">
                          <span
                            className={`inline-flex rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${severityBadgeClass(
                              item.severity,
                            )}`}
                          >
                            {item.severity}
                          </span>
                          <span className="font-mono font-semibold text-[#0B1D3A]">{item.code}</span>
                          <span className="text-slate-500">
                            {item.source_filename} &middot; Section {item.section_number} &middot; p.
                            {item.page_number}
                          </span>
                        </div>
                        <p className="text-slate-700 leading-5">{item.description}</p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="p-6 text-xs text-slate-500">No anomalies recorded.</p>
                )}
              </section>
            )}
          </div>

          {/* Right sidebar */}
          <aside className="lg:col-span-4 space-y-4">
            <section className="rounded-2xl border border-[#E2EAF6] bg-white p-4 shadow-[0_4px_16px_rgba(11,29,58,0.03)]">
              <h2 className="inline-flex items-center gap-2 text-sm font-bold text-[#0B1D3A] mb-3">
                <FolderOpen className="h-4 w-4 text-[#0A52CC]" />
                Browse by Category
              </h2>
              <ul className="space-y-1.5">
                {Object.entries(categoryCounts).map(([cat, count]) => (
                  <li key={cat}>
                    <button
                      type="button"
                      onClick={() => {
                        setCategoryFilter(cat === categoryFilter ? "All" : cat);
                        setTab("documents");
                      }}
                      className={`flex w-full items-center justify-between rounded-xl px-3 py-2 text-xs font-medium transition-colors ${
                        categoryFilter === cat
                          ? "bg-[#EAF2FF] text-[#0A52CC] font-semibold"
                          : "text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <span>{cat}</span>
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-700 tabular-nums">
                        {count}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>

            {status && (
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-2xl border border-[#E2EAF6] bg-[#F2F7FF] p-4">
                  <FileText className="h-5 w-5 text-[#0A52CC] mb-2" />
                  <p className="text-xl font-bold text-[#0B1D3A] tabular-nums">
                    {status.documents_count}
                  </p>
                  <p className="text-[11px] text-slate-600">Total Documents</p>
                </div>
                <div className="rounded-2xl border border-[#E2EAF6] bg-[#F2F7FF] p-4">
                  <Clock className="h-5 w-5 text-[#0A52CC] mb-2" />
                  <p className="text-xl font-bold text-[#0B1D3A] tabular-nums">
                    {status.total_pages}
                  </p>
                  <p className="text-[11px] text-slate-600">Total Pages</p>
                </div>
                <div className="col-span-2 rounded-2xl border border-[#E2EAF6] bg-white p-4 text-xs space-y-1">
                  <p className="font-bold text-[#0B1D3A]">Index Status</p>
                  <p className="text-slate-600">
                    {status.indexed_canonical_chunks} canonical chunks &middot;{" "}
                    {status.duplicate_units_detected} duplicates clustered
                  </p>
                  <p className="text-[11px] text-slate-500 font-mono truncate">
                    {status.embedding_model} ({status.embedding_dimension || "—"}d)
                  </p>
                </div>
              </div>
            )}
          </aside>
        </div>
      </div>
    </div>
  );
}
