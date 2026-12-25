import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookOpen,
  FileText,
  Home,
  LayoutGrid,
  Layers,
  LogOut,
  MessageSquare,
  MessageSquareText,
  Settings,
  Star,
  X,
} from "lucide-react";
import { FinBaseLogo } from "../common/FinBaseLogo";
import { useAuth } from "../../contexts/AuthContext";

const PRIMARY_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: Home },
  { to: "/ask", label: "Ask FinBase", icon: MessageSquare },
  { to: "/conversations", label: "Conversations", icon: MessageSquareText },
  { to: "/knowledge-base", label: "Knowledge Base", icon: Layers },
  { to: "/support-topics", label: "Support Topics", icon: LayoutGrid },
  { to: "/feedback", label: "Feedback", icon: Star },
];

interface DashboardSidebarProps {
  onCloseMobile?: () => void;
}

export function DashboardSidebar({ onCloseMobile }: DashboardSidebarProps) {
  const { isAuthenticated, signout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = async () => {
    onCloseMobile?.();
    await signout();
    navigate("/", { replace: true });
  };

  return (
    <div className="relative flex h-full w-full flex-col bg-white border-r border-slate-200/80 overflow-hidden">
      {/* Subtle bottom soft-blue wave echoing reference screenshot */}
      <div
        className="pointer-events-none absolute -bottom-10 -left-10 h-44 w-72 rounded-full bg-[#E8F1FF]/80 blur-2xl"
        aria-hidden="true"
      />

      <div className="relative flex h-16 items-center justify-between px-5 border-b border-slate-100">
        <Link to="/" aria-label="FinBase Home">
          <FinBaseLogo />
        </Link>
        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation sidebar"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <nav aria-label="Dashboard navigation" className="relative flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {PRIMARY_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/dashboard"}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-[14px] font-medium transition-colors ${
                isActive
                  ? "bg-[#EAF2FF] text-[#0A52CC] font-semibold"
                  : "text-[#0B1D3A]/85 hover:bg-slate-50 hover:text-[#0A52CC]"
              }`
            }
          >
            {({ isActive }) => (
              <>
                <Icon className={`h-[18px] w-[18px] shrink-0 ${isActive ? "text-[#0A52CC]" : "text-slate-600"}`} />
                <span>{label}</span>
              </>
            )}
          </NavLink>
        ))}

        <div className="my-4 border-t border-slate-100" />

        <NavLink
          to="/settings"
          onClick={onCloseMobile}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-[14px] font-medium transition-colors ${
              isActive
                ? "bg-[#EAF2FF] text-[#0A52CC] font-semibold"
                : "text-[#0B1D3A]/85 hover:bg-slate-50 hover:text-[#0A52CC]"
            }`
          }
        >
          <Settings className="h-[18px] w-[18px] shrink-0 text-slate-600" />
          <span>Settings</span>
        </NavLink>

        {isAuthenticated ? (
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-[14px] font-medium text-[#0B1D3A]/85 hover:bg-rose-50 hover:text-rose-700 transition-colors"
          >
            <LogOut className="h-[18px] w-[18px] shrink-0 text-slate-600" />
            <span>Logout</span>
          </button>
        ) : (
          <Link
            to="/signin"
            onClick={onCloseMobile}
            className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-[14px] font-medium text-[#0A52CC] hover:bg-blue-50 transition-colors"
          >
            <LogOut className="h-[18px] w-[18px] shrink-0" />
            <span>Sign In</span>
          </Link>
        )}
      </nav>

      {/* Contextual Knowledge Base helper card on Ask / KB pages (matching Screenshots 2 & 3) */}
      {(location.pathname === "/ask" || location.pathname === "/knowledge-base") && (
        <div className="relative p-3.5">
          <div className="rounded-2xl border border-[#DCE8FA] bg-[#F2F7FF] p-4 text-center">
            <div className="mx-auto mb-2.5 flex h-10 w-10 items-center justify-center rounded-xl bg-white text-[#0A52CC] shadow-sm">
              {location.pathname === "/ask" ? (
                <BookOpen className="h-5 w-5" />
              ) : (
                <FileText className="h-5 w-5" />
              )}
            </div>
            <p className="text-xs font-bold text-[#0B1D3A]">
              {location.pathname === "/ask" ? "FinBase Knowledge Base" : "Need Quick Help?"}
            </p>
            <p className="mt-1 text-[11px] leading-4 text-slate-600">
              {location.pathname === "/ask"
                ? "Explore official policies, SOPs and guides."
                : "Ask FinBase AI Assistant for instant, policy-based answers."}
            </p>
            <Link
              to={location.pathname === "/ask" ? "/knowledge-base" : "/ask"}
              className="mt-3 inline-flex w-full items-center justify-center gap-1 rounded-xl border border-[#C6DAFA] bg-white px-3 py-1.5 text-xs font-semibold text-[#0A52CC] hover:bg-[#EAF2FF] transition-colors"
            >
              {location.pathname === "/ask" ? "Browse Documents" : "Ask a Question"}
              <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
