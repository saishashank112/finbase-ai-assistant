import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../services/apiClient";
import { apiService } from "../services/apiService";
import type { DashboardSummaryResponse, DocumentRecord } from "../types/api";
import {
  ActivityOverviewCard,
  AskFinBaseCard,
  KnowledgeBasePreviewCard,
  RecentConversationsCard,
  ServiceCategoryGrid,
  WelcomeSection,
} from "../components/dashboard/DashboardWidgets";
import { ErrorBanner, Spinner } from "../components/common/UiPrimitives";
import { useAuth } from "../contexts/AuthContext";

interface DashboardPageProps {
  onNotificationsChange?: (notifs: DashboardSummaryResponse["notifications"]) => void;
}

export function DashboardPage({ onNotificationsChange }: DashboardPageProps) {
  const { user, loading: authLoading, isAuthenticated } = useAuth();
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sum, docs] = await Promise.all([
        apiService.getDashboardSummary(),
        apiService.listDocuments(),
      ]);
      setSummary(sum);
      setDocuments(docs);
      onNotificationsChange?.(sum.notifications);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        // apiClient already cleared the invalid token and notified AuthContext;
        // ProtectedRoute will redirect cleanly to /signin.
        setSummary(null);
        return;
      }
      setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, [onNotificationsChange]);

  useEffect(() => {
    if (authLoading || !isAuthenticated) return;
    load();
  }, [authLoading, isAuthenticated, load]);

  if (authLoading || loading) return <Spinner label="Loading your FinBase dashboard..." />;
  if (error || !summary) {
    return (
      <div className="p-6 max-w-4xl mx-auto">
        <ErrorBanner message={error || "Dashboard data unavailable."} onRetry={load} />
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-7">
      <div className="mx-auto max-w-[1220px] space-y-6">
        <WelcomeSection
          userName={summary.user.full_name || user?.full_name || "Customer"}
          activity={summary.activity}
        />
        <ServiceCategoryGrid />
        <AskFinBaseCard />

        <div className="grid gap-5 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <RecentConversationsCard conversations={summary.recent_conversations} />
          </div>
          <div className="lg:col-span-4">
            <KnowledgeBasePreviewCard documents={documents} />
          </div>
          <div className="lg:col-span-3">
            <ActivityOverviewCard activity={summary.activity} />
          </div>
        </div>
      </div>
    </div>
  );
}
