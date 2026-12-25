import { Link } from "react-router-dom";
import { BookOpen, MessageSquare } from "lucide-react";
import heroBuilding from "../../assets/finbase-hq-hero.jpg";

export function FinalCTA() {
  return (
    <section className="bg-white pb-16 pt-6 lg:pb-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden rounded-3xl border border-[#DCE8FA] bg-[#E8F1FE] px-6 py-12 sm:px-12 lg:py-14">
          <div className="pointer-events-none absolute inset-0">
            <img
              src={heroBuilding}
              alt="FinBase headquarters"
              className="h-full w-full object-cover object-[80%_center]"
            />
            <div
              className="absolute inset-0"
              style={{
                background:
                  "linear-gradient(90deg, #E8F1FE 0%, #E8F1FE 38%, rgba(232,241,254,0.88) 54%, rgba(232,241,254,0.12) 78%, rgba(232,241,254,0) 100%)",
              }}
            />
          </div>

          <div className="relative max-w-lg">
            <h2 className="text-3xl font-bold tracking-tight text-[#0B1D3A] sm:text-4xl">
              Ready to Get Help?
            </h2>
            <p className="mt-3 text-base leading-7 text-slate-700">
              Ask your question now and get instant, policy-based answers from FinBase.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3.5">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-[#0A52CC] px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-[#083F9E] transition-colors"
              >
                <MessageSquare className="h-4 w-4" />
                Start a Conversation
              </Link>
              <Link
                to="/knowledge-base"
                className="inline-flex items-center gap-2 rounded-xl border border-[#BBD1F2] bg-white/95 px-6 py-3 text-sm font-semibold text-[#0B1D3A] hover:border-[#0A52CC] hover:text-[#0A52CC] transition-colors"
              >
                <BookOpen className="h-4 w-4" />
                Explore Policies
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
