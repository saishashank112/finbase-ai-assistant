import { Link } from "react-router-dom";
import { BookOpen, MessageSquare } from "lucide-react";
import heroBuilding from "../../assets/finbase-hq-hero.jpg";

export function HeroSection() {
  return (
    <section
      id="home"
      className="relative overflow-hidden bg-white"
    >
      {/* Background building photograph fading smoothly into clean white on left */}
      <div className="pointer-events-none absolute inset-0">
        <img
          src={heroBuilding}
          alt="FinBase corporate headquarters"
          className="h-full w-full object-cover object-[78%_center] lg:object-right"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(90deg, #ffffff 0%, #ffffff 34%, rgba(255,255,255,0.92) 48%, rgba(255,255,255,0.18) 68%, rgba(255,255,255,0) 100%)",
          }}
        />
        <div
          className="absolute inset-x-0 bottom-0 h-16"
          style={{
            background: "linear-gradient(180deg, rgba(255,255,255,0) 0%, #ffffff 100%)",
          }}
        />
      </div>

      <div className="relative mx-auto max-w-7xl px-4 pb-16 pt-14 sm:px-6 lg:px-8 lg:pb-24 lg:pt-20">
        <div className="max-w-xl">
          <div className="mb-4 inline-flex items-center gap-2 text-xs font-bold tracking-[0.14em] uppercase text-[#0A52CC]">
            <span className="h-[2px] w-4 rounded-full bg-[#0A52CC]" aria-hidden="true" />
            FinBase Customer Support
          </div>

          <h1 className="text-4xl font-bold tracking-tight text-[#0B1D3A] sm:text-5xl lg:text-[52px] lg:leading-[1.12]">
            Get Instant Answers to Your FinBase Queries
          </h1>

          <p className="mt-5 text-base leading-7 text-slate-600 sm:text-[17px]">
            Find accurate information about your accounts, payments, cards, loans, deposits, and
            more &mdash; based on official FinBase policies.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3.5">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-[#0A4DB8] px-6 py-3.5 text-sm font-semibold text-white shadow-[0_8px_20px_rgba(10,77,184,0.22)] hover:bg-[#083E96] transition-colors"
            >
              <MessageSquare className="h-4 w-4" />
              Start a Conversation
            </Link>
            <Link
              to="/knowledge-base"
              className="inline-flex items-center gap-2 rounded-xl border border-[#CBD8EC] bg-white/95 px-6 py-3.5 text-sm font-semibold text-[#0B1D3A] hover:border-[#0A52CC] hover:text-[#0A52CC] transition-colors"
            >
              <BookOpen className="h-4 w-4" />
              Browse Policies
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
