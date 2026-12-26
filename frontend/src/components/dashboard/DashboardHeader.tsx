import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bell,
  ChevronDown,
  LogOut,
  Menu,
  Search,
  Settings,
  User,
} from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import type { DashboardNotification } from "../../types/api";

interface DashboardHeaderProps {
  onOpenMobileMenu: () => void;
  searchPlaceholder?: string;
  notifications?: DashboardNotification[];
}

export function DashboardHeader({
  onOpenMobileMenu,
  searchPlaceholder = "Search policies, services, or topics...",
  notifications = [],
}: DashboardHeaderProps) {
  const { user, isAuthenticated, signout } = useAuth();
  const navigate = useNavigate();

  const [searchTerm, setSearchTerm] = useState("");
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement | null>(null);
  const notifRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) {
        setProfileOpen(false);
      }
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setNotifOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchTerm.trim();
    if (!q) {
      navigate("/knowledge-base");
      return;
    }
    navigate(`/knowledge-base?q=${encodeURIComponent(q)}`);
  };

  const handleSignOut = async () => {
    setProfileOpen(false);
    await signout();
    navigate("/", { replace: true });
  };

  const initial = (user?.full_name || "U").trim().charAt(0).toUpperCase();

  return (
    <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-slate-200/80 bg-white px-4 lg:px-7">
      <div className="flex flex-1 items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <form onSubmit={handleSearch} className="relative w-full max-w-md">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <label htmlFor="global-dashboard-search" className="sr-only">
            Search policies, services, or topics
          </label>
          <input
            id="global-dashboard-search"
            type="search"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder={searchPlaceholder}
            className="w-full rounded-xl border border-[#DCE6F5] bg-[#F8FAFD] py-2 pl-10 pr-4 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:border-[#0A52CC] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0A52CC]/15 transition-colors"
          />
        </form>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        {/* Notifications dropdown */}
        <div ref={notifRef} className="relative">
          <button
            type="button"
            onClick={() => {
              setNotifOpen((o) => !o);
              setProfileOpen(false);
            }}
            aria-label="Notifications"
            className="relative rounded-xl p-2 text-slate-600 hover:bg-slate-100 transition-colors"
          >
            <Bell className="h-5 w-5" />
            {notifications.length > 0 && (
              <span
                className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500 ring-2 ring-white"
                aria-label={`${notifications.length} notifications`}
              />
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-80 max-w-[90vw] rounded-2xl border border-[#E2EAF6] bg-white p-3 shadow-xl z-40">
              <p className="px-2 pb-2 text-xs font-bold text-[#0B1D3A] border-b border-slate-100">
                Notifications ({notifications.length})
              </p>
              {notifications.length === 0 ? (
                <p className="px-2 py-4 text-xs text-slate-500 text-center">
                  All systems look good — no active alerts.
                </p>
              ) : (
                <ul className="mt-2 space-y-1.5">
                  {notifications.map((n) => (
                    <li
                      key={n.id}
                      className={`rounded-xl border px-3 py-2 text-xs ${
                        n.severity === "warning"
                          ? "border-amber-200 bg-amber-50 text-amber-900"
                          : "border-blue-100 bg-blue-50/70 text-slate-800"
                      }`}
                    >
                      <p className="font-semibold">{n.title}</p>
                      <p className="mt-0.5 text-[11px] opacity-85">{n.detail}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* Profile / Workspace indicator (no sign-in required) */}
        {isAuthenticated && user ? (
          <div ref={profileRef} className="relative">
            <button
              type="button"
              onClick={() => {
                setProfileOpen((o) => !o);
                setNotifOpen(false);
              }}
              className="flex items-center gap-2.5 rounded-xl py-1 pl-1 pr-2 hover:bg-slate-100 transition-colors"
              aria-expanded={profileOpen}
              aria-haspopup="menu"
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#244E9C] text-sm font-bold text-white shadow-sm">
                {initial}
              </span>
              <span className="hidden sm:inline text-sm font-semibold text-[#0B1D3A] max-w-[140px] truncate">
                {user.full_name}
              </span>
              <ChevronDown className="h-4 w-4 text-slate-400 hidden sm:inline" />
            </button>

            {profileOpen && (
              <div
                role="menu"
                className="absolute right-0 mt-2 w-56 rounded-2xl border border-[#E2EAF6] bg-white p-1.5 shadow-xl z-40"
              >
                <div className="px-3 py-2 border-b border-slate-100 mb-1">
                  <p className="text-xs font-bold text-[#0B1D3A] truncate">{user.full_name}</p>
                  <p className="text-[11px] text-slate-500 truncate">{user.email}</p>
                </div>
                <Link
                  to="/settings"
                  role="menuitem"
                  onClick={() => setProfileOpen(false)}
                  className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
                >
                  <User className="h-3.5 w-3.5 text-slate-500" />
                  My Profile
                </Link>
                <Link
                  to="/settings"
                  role="menuitem"
                  onClick={() => setProfileOpen(false)}
                  className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
                >
                  <Settings className="h-3.5 w-3.5 text-slate-500" />
                  Account Settings
                </Link>
                <button
                  type="button"
                  role="menuitem"
                  onClick={handleSignOut}
                  className="mt-1 flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium text-rose-700 hover:bg-rose-50 border-t border-slate-100"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  Sign Out
                </button>
              </div>
            )}
          </div>
        ) : (
          <Link
            to="/settings"
            className="flex items-center gap-2.5 rounded-xl py-1 pl-1 pr-2.5 hover:bg-slate-100 transition-colors"
            title="Workspace Settings"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#244E9C] text-xs font-bold text-white shadow-sm">
              FB
            </span>
            <span className="hidden sm:inline text-sm font-semibold text-[#0B1D3A]">
              FinBase
            </span>
          </Link>
        )}
      </div>
    </header>
  );
}
