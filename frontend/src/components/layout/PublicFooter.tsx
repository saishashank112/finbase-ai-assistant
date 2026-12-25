import { Link } from "react-router-dom";
import { Lock, ShieldCheck } from "lucide-react";
import { FinBaseLogo } from "../common/FinBaseLogo";

const FOOTER_COLUMNS = [
  {
    title: "Support",
    links: [
      { label: "Help Center", href: "/#how-it-works" },
      { label: "Ask FinBase AI", to: "/dashboard" },
      { label: "Policy Knowledge Base", to: "/knowledge-base" },
      { label: "Evaluation Metrics", to: "/evaluation" },
    ],
  },
  {
    title: "Products",
    links: [
      { label: "Savings & Banking", href: "/#services" },
      { label: "Credit Cards", href: "/#topics" },
      { label: "Personal Loans", href: "/#topics" },
      { label: "Fixed Deposits", href: "/#topics" },
      { label: "Payments & UPI", href: "/#topics" },
    ],
  },
  {
    title: "Resources",
    links: [
      { label: "Policy Documents", to: "/knowledge-base" },
      { label: "How It Works", href: "/#how-it-works" },
      { label: "Key Features", href: "/#features" },
      { label: "Support Topics", href: "/#topics" },
    ],
  },
  {
    title: "Company",
    links: [
      { label: "Why FinBase", href: "/#why-finbase" },
      { label: "Sign In", to: "/signin" },
      { label: "Create Account", to: "/signup" },
      { label: "Privacy Policy", to: "/signup#privacy" },
      { label: "Terms of Service", to: "/signup#terms" },
    ],
  },
];

export function PublicFooter() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12">
          {/* Brand column */}
          <div className="lg:col-span-4 space-y-4">
            <Link to="/" aria-label="FinBase Home">
              <FinBaseLogo />
            </Link>
            <p className="max-w-xs text-sm leading-6 text-slate-600">
              AI-powered customer support grounded in official FinBase product policies for
              banking, cards, loans, payments, deposits, and KYC.
            </p>
            <p className="text-xs text-slate-400">
              Toll-free Fraud Helpline (per policy doc):{" "}
              <span className="font-medium text-slate-600">1800-346-2273</span>
            </p>
          </div>

          {/* 4 link columns */}
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-4 lg:col-span-8">
            {FOOTER_COLUMNS.map((col) => (
              <div key={col.title}>
                <h3 className="text-sm font-bold text-[#0B1D3A]">{col.title}</h3>
                <ul className="mt-3.5 space-y-2.5 text-sm text-slate-600">
                  {col.links.map((item) => (
                    <li key={item.label}>
                      {"to" in item && item.to ? (
                        <Link
                          to={item.to}
                          className="hover:text-[#0A52CC] transition-colors"
                        >
                          {item.label}
                        </Link>
                      ) : (
                        <a
                          href={item.href}
                          className="hover:text-[#0A52CC] transition-colors"
                        >
                          {item.label}
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* Bottom bar — truthful claims only */}
        <div className="mt-10 flex flex-col items-start justify-between gap-4 border-t border-slate-100 pt-6 sm:flex-row sm:items-center text-xs text-slate-500">
          <p>&copy; 2026 FinBase. All rights reserved.</p>
          <div className="flex flex-wrap items-center gap-5 text-[#0B1D3A]/80 font-medium">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-[#0A52CC]" />
              Policy-Grounded Responses
            </span>
            <span className="h-3.5 w-px bg-slate-200 hidden sm:inline-block" aria-hidden="true" />
            <span className="inline-flex items-center gap-1.5">
              <Lock className="h-4 w-4 text-[#0A52CC]" />
              Source-Cited Answers
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
