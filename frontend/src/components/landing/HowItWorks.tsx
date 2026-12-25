import { ArrowRight, FileCheck2, FileSearch, MessageSquareMore } from "lucide-react";

const STEPS = [
  {
    number: "1.",
    title: "Ask Your Query",
    description: "Type your question in plain language.",
    icon: MessageSquareMore,
  },
  {
    number: "2.",
    title: "Find the Right Information",
    description: "We search across FinBase policy documents.",
    icon: FileSearch,
  },
  {
    number: "3.",
    title: "Get a Clear Answer",
    description: "Receive an accurate answer with source reference.",
    icon: FileCheck2,
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="bg-white py-16 lg:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto">
          <div className="inline-flex items-center gap-3 text-xs font-bold tracking-[0.14em] uppercase text-[#0A52CC]">
            <span className="h-px w-8 bg-[#BFD5F5]" aria-hidden="true" />
            How It Works
            <span className="h-px w-8 bg-[#BFD5F5]" aria-hidden="true" />
          </div>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#0B1D3A] sm:text-[38px]">
            Get Answers in 3 Simple Steps
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Ask your question, we search official policies, and give you a clear, reliable answer.
          </p>
        </div>

        <div className="mt-12 grid items-center gap-5 lg:grid-cols-[1fr_auto_1fr_auto_1fr]">
          {STEPS.map((step, idx) => {
            const Icon = step.icon;
            return (
              <div key={step.title} className="contents">
                <div className="flex items-start gap-4 rounded-2xl border border-[#E2EAF6] bg-white p-6 shadow-[0_6px_24px_rgba(11,29,58,0.04)]">
                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#EEF5FF] text-[#0A52CC]">
                    <Icon className="h-7 w-7" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-[#0B1D3A]">
                      {step.number} {step.title}
                    </h3>
                    <p className="mt-1.5 text-sm leading-6 text-slate-600">{step.description}</p>
                  </div>
                </div>
                {idx < STEPS.length - 1 && (
                  <div className="hidden lg:flex items-center justify-center text-[#1565D8]" aria-hidden="true">
                    <ArrowRight className="h-5 w-5" />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
