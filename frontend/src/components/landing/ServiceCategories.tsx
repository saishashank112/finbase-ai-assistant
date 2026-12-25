import { Link } from "react-router-dom";
import {
  BadgeIndianRupee,
  Coins,
  CreditCard,
  FileText,
  Landmark,
  ShieldCheck,
  Smartphone,
  Zap,
} from "lucide-react";

const CATEGORIES = [
  {
    title: "Savings & Banking",
    subtitle: "Interest, limits, charges",
    icon: Landmark,
  },
  {
    title: "Fixed Deposits & Wealth",
    subtitle: "Rates, tenure, withdrawal",
    icon: Coins,
  },
  {
    title: "Credit Cards",
    subtitle: "Fees, rewards, usage",
    icon: CreditCard,
  },
  {
    title: "Personal Loans",
    subtitle: "Eligibility, rates, foreclosure",
    icon: BadgeIndianRupee,
  },
  {
    title: "Payments & UPI",
    subtitle: "Limits, refunds, disputes",
    icon: Smartphone,
  },
  {
    title: "KYC & Security",
    subtitle: "Verification, fraud protection",
    icon: ShieldCheck,
  },
];

const TRUST_STRIP = [
  {
    icon: Zap,
    title: "Quick & Reliable",
    description: "Get policy-grounded answers in seconds",
  },
  {
    icon: FileText,
    title: "Policy Based",
    description: "Information from official FinBase documents",
  },
  {
    icon: ShieldCheck,
    title: "Secure & Private",
    description: "Citation-verified answers without exposing account data",
  },
];

export function ServiceCategories() {
  return (
    <section id="services" className="bg-white pb-14 pt-2">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {CATEGORIES.map(({ title, subtitle, icon: Icon }) => (
            <Link
              key={title}
              to="/knowledge-base"
              className="group flex flex-col items-center rounded-2xl border border-[#E2EAF6] bg-white px-4 py-6 text-center shadow-[0_6px_24px_rgba(11,29,58,0.04)] hover:border-[#B4CCF2] hover:shadow-[0_10px_28px_rgba(10,82,204,0.09)] transition-all"
            >
              <div className="mb-3.5 flex h-12 w-12 items-center justify-center rounded-xl bg-[#F0F6FF] text-[#0A52CC] group-hover:bg-[#0A52CC] group-hover:text-white transition-colors">
                <Icon className="h-6 w-6" />
              </div>
              <h2 className="text-[14px] font-bold text-[#0B1D3A] leading-snug">{title}</h2>
              <p className="mt-1 text-xs text-slate-500 leading-relaxed">{subtitle}</p>
            </Link>
          ))}
        </div>

        {/* Light blue trust strip */}
        <div className="mt-6 grid gap-5 rounded-2xl border border-[#E1ECFC] bg-[#F2F7FF] px-6 py-5 md:grid-cols-3 md:divide-x md:divide-[#D5E3F8]">
          {TRUST_STRIP.map(({ icon: Icon, title, description }) => (
            <div key={title} className="flex items-center gap-3.5 md:px-5 first:md:pl-0">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white text-[#0A3075] shadow-sm">
                <Icon className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-bold text-[#0B1D3A]">{title}</p>
                <p className="text-xs text-slate-600">{description}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
