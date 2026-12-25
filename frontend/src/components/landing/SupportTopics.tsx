import { Link } from "react-router-dom";
import {
  ArrowRight,
  BadgeIndianRupee,
  Coins,
  CreditCard,
  ExternalLink,
  FileCheck2,
  Landmark,
  ShieldCheck,
  Smartphone,
} from "lucide-react";

const TOPICS = [
  {
    title: "Savings & Banking",
    description: "Account features, limits, charges and fund transfers",
    icon: Landmark,
  },
  {
    title: "Fixed Deposits & Wealth",
    description: "FD rates, tenure, premature withdrawal and investments",
    icon: Coins,
  },
  {
    title: "Credit Cards",
    description: "Card types, fees, rewards and repayment",
    icon: CreditCard,
  },
  {
    title: "Personal Loans",
    description: "Eligibility, interest rates, EMI and foreclosure",
    icon: BadgeIndianRupee,
  },
  {
    title: "Payments & UPI",
    description: "Transaction limits, refunds and payment issues",
    icon: Smartphone,
  },
  {
    title: "KYC & Security",
    description: "Verification, required documents and fraud protection",
    icon: ShieldCheck,
  },
];

export function SupportTopics() {
  return (
    <section id="topics" className="bg-white py-16 lg:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto">
          <h2 className="text-3xl font-bold tracking-tight text-[#0B1D3A] sm:text-[38px]">
            Explore Support Topics
          </h2>
          <p className="mt-2.5 text-base text-slate-600">
            Get instant help on our key financial services
          </p>
        </div>

        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {TOPICS.map(({ title, description, icon: Icon }) => (
            <Link
              key={title}
              to="/dashboard"
              className="group flex items-center gap-4 rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_6px_20px_rgba(11,29,58,0.03)] hover:border-[#B4CCF2] hover:shadow-[0_10px_28px_rgba(10,82,204,0.08)] transition-all"
            >
              <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#EEF5FF] text-[#0A52CC] group-hover:bg-[#0A52CC] group-hover:text-white transition-colors">
                <Icon className="h-6 w-6" />
              </div>
              <div className="min-w-0 flex-1">
                <h3 className="text-[15px] font-bold text-[#0B1D3A]">{title}</h3>
                <p className="mt-1 text-xs leading-5 text-slate-600">{description}</p>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-[#1565D8] transition-transform group-hover:translate-x-1" />
            </Link>
          ))}
        </div>

        {/* Full-width deep navy Knowledge Base CTA banner */}
        <div
          id="knowledge-base-cta"
          className="mt-12 flex flex-col items-start justify-between gap-6 rounded-2xl px-6 py-7 text-white shadow-[0_14px_34px_rgba(7,37,92,0.22)] md:flex-row md:items-center md:px-10"
          style={{
            background: "linear-gradient(100deg, #072A6F 0%, #0A3D91 55%, #06255F 100%)",
          }}
        >
          <div className="flex items-center gap-5">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white/12 text-white">
              <FileCheck2 className="h-7 w-7" />
            </div>
            <div className="h-10 w-px bg-white/20 hidden sm:block" aria-hidden="true" />
            <div>
              <h3 className="text-xl font-bold sm:text-2xl">Browse Official Policies</h3>
              <p className="mt-1 text-sm text-blue-100">
                Explore FinBase product policies, SOPs, and customer guidelines.
              </p>
            </div>
          </div>

          <Link
            to="/knowledge-base"
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-semibold text-[#0B1D3A] shadow-sm hover:bg-blue-50 transition-colors"
          >
            View Knowledge Base
            <ExternalLink className="h-4 w-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}
