import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Menu, Search, X } from "lucide-react";
import { FinBaseLogo } from "../common/FinBaseLogo";
import { useAuth } from "../../contexts/AuthContext";

interface PublicNavbarProps {
  variant?: "landing" | "signup" | "signin";
  onSearchClick?: () => void;
}

const NAV_LINKS = [
  { label: "Home", href: "/#home", key: "home" },
  { label: "Help Center", href: "/#how-it-works", key: "help" },
  { label: "Banking", href: "/#services", key: "banking" },
  { label: "Cards", href: "/#topics", key: "cards" },
  { label: "Loans", href: "/#topics", key: "loans" },
  { label: "Wealth", href: "/#topics", key: "wealth" },
  { label: "Security", href: "/#why-finbase", key: "security" },
];

export function PublicNavbar({ variant = "landing", onSearchClick }: PublicNavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  if (variant === "signin") {
    return (
      <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" aria-label="FinBase Home">
            <FinBaseLogo />
          </Link>
          <Link
            to="/"
            className="text-sm font-semibold text-[#0B3C91] hover:text-[#082B6B] transition-colors"
          >
            &larr; Back to Home
          </Link>
        </div>
      </header>
    );
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-100 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-[72px] max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <Link to="/" className="shrink-0" aria-label="FinBase Customer Support Home">
          <FinBaseLogo subtitle={variant === "landing" ? "Customer Support" : undefined} />
        </Link>

        {/* Desktop navigation */}
        <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-6">
          {NAV_LINKS.map((item) => {
            const isActive =
              item.key === "home" && location.pathname === "/" && !location.hash;
            return (
              <a
                key={item.label}
                href={item.href}
                className={`relative py-2 text-[14px] font-medium transition-colors ${
                  isActive
                    ? "text-[#0B3C91]"
                    : "text-[#0B1D3A]/85 hover:text-[#0B3C91]"
                }`}
              >
                {item.label}
                {isActive && (
                  <span className="absolute inset-x-0 bottom-0 h-[2px] rounded-full bg-[#1565D8]" />
                )}
              </a>
            );
          })}
        </nav>

        {/* Right actions */}
        <div className="hidden lg:flex items-center gap-3 shrink-0">
          {variant === "landing" && onSearchClick && (
            <button
              type="button"
              onClick={onSearchClick}
              aria-label="Search policies and support topics"
              className="rounded-lg p-2 text-[#0B1D3A] hover:bg-slate-100 transition-colors"
            >
              <Search className="h-[18px] w-[18px]" />
            </button>
          )}

          {variant === "signup" ? (
            <>
              <Link
                to="/signin"
                className="rounded-lg border border-[#D4DFEE] bg-white px-4 py-2 text-sm font-semibold text-[#0B3C91] hover:bg-[#F0F6FF] transition-colors"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                className="rounded-lg bg-[#0A52CC] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-[#083F9E] transition-colors"
              >
                Get Started
              </Link>
            </>
          ) : isAuthenticated ? (
            <Link
              to="/dashboard"
              className="rounded-lg bg-[#0A3075] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#08245A] transition-colors"
            >
              Open Dashboard
            </Link>
          ) : (
            <Link
              to="/signin"
              className="rounded-lg bg-[#0A3075] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#08245A] transition-colors"
            >
              Support Login
            </Link>
          )}
        </div>

        {/* Mobile menu trigger */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          className="rounded-lg p-2 text-[#0B1D3A] hover:bg-slate-100 lg:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile menu panel */}
      {mobileOpen && (
        <div className="border-t border-slate-100 bg-white px-4 pb-4 pt-2 lg:hidden">
          <nav className="flex flex-col space-y-1">
            {NAV_LINKS.map((item) => (
              <a
                key={item.label}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg px-3 py-2 text-sm font-medium text-[#0B1D3A] hover:bg-[#F0F6FF] hover:text-[#0B3C91]"
              >
                {item.label}
              </a>
            ))}
          </nav>
          <div className="mt-3 flex flex-col gap-2 border-t border-slate-100 pt-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg bg-[#0A3075] px-4 py-2.5 text-center text-sm font-semibold text-white"
              >
                Open Dashboard
              </Link>
            ) : (
              <>
                <Link
                  to="/signin"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg border border-[#D4DFEE] px-4 py-2.5 text-center text-sm font-semibold text-[#0B3C91]"
                >
                  Support Login
                </Link>
                <Link
                  to="/signup"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg bg-[#0A52CC] px-4 py-2.5 text-center text-sm font-semibold text-white"
                >
                  Create Account
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
