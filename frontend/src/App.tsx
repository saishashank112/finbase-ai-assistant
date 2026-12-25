import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import { ProtectedRoute, PublicOnlyRoute } from "./routes/RouteGuards";
import { AppShell } from "./components/layout/AppShell";
import { LandingPage } from "./pages/LandingPage";
import { SignupPage } from "./pages/SignupPage";
import { SigninPage } from "./pages/SigninPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ChatPage } from "./pages/ChatPage";
import { ConversationsPage } from "./pages/ConversationsPage";
import { KnowledgeBasePage } from "./pages/KnowledgeBasePage";
import { SupportTopicsPage } from "./pages/SupportTopicsPage";
import { FeedbackPage } from "./pages/FeedbackPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { SettingsPage } from "./pages/SettingsPage";
import { apiService } from "./services/apiService";
import type { DashboardNotification, HealthResponse, MessageRecord } from "./types/api";

export function AppContent() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [notifications, setNotifications] = useState<DashboardNotification[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageRecord[]>([]);
  const [retrievalStrategy, setRetrievalStrategy] = useState("hybrid");
  const [categoryFilter, setCategoryFilter] = useState("");

  useEffect(() => {
    apiService.getHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  const handleNewConversation = () => {
    setActiveConversationId(null);
    setMessages([]);
  };

  const handleSelectConversation = async (id: string) => {
    try {
      const detail = await apiService.getConversation(id);
      setActiveConversationId(detail.conversation_id);
      setMessages(detail.messages);
    } catch {
      // ignore invalid selection
    }
  };

  const handleDeletedConversation = (id: string) => {
    if (activeConversationId === id) {
      setActiveConversationId(null);
      setMessages([]);
    }
  };

  return (
    <Routes>
      {/* Public marketing & authentication routes */}
      <Route path="/" element={<LandingPage />} />
      <Route
        path="/signup"
        element={
          <PublicOnlyRoute>
            <SignupPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/signin"
        element={
          <PublicOnlyRoute>
            <SigninPage />
          </PublicOnlyRoute>
        }
      />

      {/* Protected customer workspace */}
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <AppShell notifications={notifications}>
              <DashboardPage onNotificationsChange={setNotifications} />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/ask"
        element={
          <ProtectedRoute>
            <AppShell notifications={notifications}>
              <ChatPage
                conversationId={activeConversationId}
                messages={messages}
                onMessagesChange={setMessages}
                onConversationCreated={setActiveConversationId}
                onNewConversation={handleNewConversation}
                onSelectConversation={handleSelectConversation}
                health={health}
                retrievalStrategy={retrievalStrategy}
                categoryFilter={categoryFilter}
                onCategoryFilterChange={setCategoryFilter}
              />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/conversations"
        element={
          <ProtectedRoute>
            <AppShell notifications={notifications}>
              <ConversationsPage onDeletedConversation={handleDeletedConversation} />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/feedback"
        element={
          <ProtectedRoute>
            <AppShell notifications={notifications}>
              <FeedbackPage />
            </AppShell>
          </ProtectedRoute>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedRoute>
            <AppShell notifications={notifications}>
              <SettingsPage
                health={health}
                retrievalStrategy={retrievalStrategy}
                onRetrievalStrategyChange={setRetrievalStrategy}
                categoryFilter={categoryFilter}
                onCategoryFilterChange={setCategoryFilter}
              />
            </AppShell>
          </ProtectedRoute>
        }
      />

      {/* Publicly browseable reference & audit pages */}
      <Route
        path="/knowledge-base"
        element={
          <AppShell notifications={notifications}>
            <KnowledgeBasePage />
          </AppShell>
        }
      />
      <Route
        path="/support-topics"
        element={
          <AppShell notifications={notifications}>
            <SupportTopicsPage />
          </AppShell>
        }
      />
      <Route
        path="/evaluation"
        element={
          <AppShell notifications={notifications}>
            <EvaluationPage />
          </AppShell>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </BrowserRouter>
  );
}
