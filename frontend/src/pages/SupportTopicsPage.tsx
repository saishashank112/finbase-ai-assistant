import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, Sparkles } from "lucide-react";
import { FINBASE_CATEGORIES } from "../components/dashboard/DashboardWidgets";

export function SupportTopicsPage() {
  return (
    <div className="h-full overflow-y-auto px-4 py-6 lg:px-7">
      <div className="mx-auto max-w-[1140px] space-y-6">
        <div className="rounded-3xl border border-[#CFE1FA] bg-gradient-to-r from-[#EBF3FF] to-[#F6FAFF] px-6 py-6 sm:px-8">
          <p className="text-xs font-bold uppercase tracking-wider text-[#0A52CC]">
            Support Topics
          </p>
          <h1 className="mt-1 text-2xl font-bold text-[#0B1D3A]">
            Explore Official FinBase Policy Areas
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm text-slate-600">
            Select any of our six knowledge-base domains to ask a targeted policy question or
            inspect the underlying official PDF documentation.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {FINBASE_CATEGORIES.map(({ title, filter, icon: Icon, description, example }) => (
            <article
              key={title}
              className="flex flex-col rounded-2xl border border-[#E2EAF6] bg-white p-5 shadow-[0_4px_18px_rgba(11,29,58,0.03)] hover:border-[#B4CCF2] transition-colors"
            >
              <div className="flex items-start gap-3.5">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#EEF5FF] text-[#0A52CC]">
                  <Icon className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="text-base font-bold text-[#0B1D3A]">{title}</h2>
                  <p className="mt-1 text-xs leading-5 text-slate-600">{description}</p>
                </div>
              </div>

              <div className="mt-4 rounded-xl border border-[#E4ECFA] bg-[#F6F9FE] p-3">
                <p className="mb-1 inline-flex items-center gap-1 text-[11px] font-semibold text-[#0A52CC]">
                  <Sparkles className="h-3 w-3" />
                  Try asking
                </p>
                <Link
                  to={`/ask?category=${encodeURIComponent(filter)}&q=${encodeURIComponent(example)}`}
                  className="block text-xs leading-5 text-slate-700 hover:text-[#0A52CC] hover:underline"
                >
                  &ldquo;{example}&rdquo;
                </Link>
              </div>

              <div className="mt-auto flex items-center justify-between gap-2 pt-4 border-t border-slate-100 mt-4">
                <Link
                  to={`/knowledge-base?category=${encodeURIComponent(filter)}`}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-[#0A52CC]"
                >
                  <BookOpen className="h-3.5 w-3.5" />
                  Browse Docs
                </Link>
                <Link
                  to={`/ask?category=${encodeURIComponent(filter)}`}
                  className="inline-flex items-center gap-1 rounded-lg bg-[#0A52CC] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#083F9E] transition-colors"
                >
                  Ask Assistant
                  <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
