import { History, Layers, MessageSquareText, ShieldCheck, Zap } from "lucide-react";

const FEATURES = [
  { label: "Policy-Based\nAnswers", icon: MessageSquareText },
  { label: "Source\nReferences", icon: Layers },
  { label: "Conversation\nHistory", icon: History },
  { label: "Secure\n& Private", icon: ShieldCheck },
  { label: "Fast\nResponses", icon: Zap },
];

export function FeaturesSection() {
  return (
    <section id="features" className="bg-white pb-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-8 rounded-2xl border border-[#DFECFE] bg-[#F1F6FE] px-6 py-8 lg:flex-row lg:items-center lg:px-10">
          <div className="lg:w-72 lg:shrink-0 lg:border-r lg:border-[#D0E0F7] lg:pr-8">
            <h2 className="text-2xl font-bold text-[#0B1D3A]">Key Features</h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              A reliable, policy-based support experience for all your financial needs.
            </p>
          </div>

          <div className="grid flex-1 grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-5">
            {FEATURES.map(({ label, icon: Icon }) => (
              <div key={label} className="flex flex-col items-center text-center gap-2.5">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white text-[#0A52CC] shadow-sm">
                  <Icon className="h-5 w-5" />
                </div>
                <span className="text-sm font-semibold text-[#0B1D3A] whitespace-pre-line leading-snug">
                  {label}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
