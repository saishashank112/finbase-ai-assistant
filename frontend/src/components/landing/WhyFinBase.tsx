import { BookOpenCheck, Landmark, ShieldCheck } from "lucide-react";
import cornerBuilding from "../../assets/finbase-hq-corner.jpg";

const PILLARS = [
  {
    icon: BookOpenCheck,
    label: "Six Official\nPolicy Documents",
  },
  {
    icon: Landmark,
    label: "Wide Range of\nFinancial Products",
  },
  {
    icon: ShieldCheck,
    label: "Grounded, Cited\n& Transparent",
  },
];

export function WhyFinBase() {
  return (
    <section id="why-finbase" className="relative overflow-hidden bg-white py-12 lg:py-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="relative lg:col-span-5 overflow-hidden rounded-2xl">
            <img
              src={cornerBuilding}
              alt="FinBase corporate building facade"
              className="h-[280px] w-full object-cover object-center sm:h-[320px]"
            />
            <div
              className="pointer-events-none absolute inset-0"
              style={{
                background:
                  "linear-gradient(90deg, rgba(255,255,255,0) 60%, rgba(255,255,255,0.92) 100%)",
              }}
            />
          </div>

          <div className="lg:col-span-7 lg:pl-6">
            <div className="inline-flex items-center gap-2 text-xs font-bold tracking-[0.14em] uppercase text-[#0A52CC]">
              <span className="h-[2px] w-4 rounded-full bg-[#0A52CC]" aria-hidden="true" />
              Why FinBase
            </div>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-[#0B1D3A] sm:text-[38px] leading-tight">
              Your Trusted Financial Partner
            </h2>
            <p className="mt-3 max-w-xl text-base leading-7 text-slate-600">
              Banking, payments, cards, loans, deposits, and wealth support unified in one
              platform &mdash; backed by official FinBase guidelines and transparent source
              citations.
            </p>

            <div className="mt-8 grid gap-5 sm:grid-cols-3">
              {PILLARS.map(({ icon: Icon, label }) => (
                <div key={label} className="flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EEF5FF] text-[#0A52CC]">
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
      </div>
    </section>
  );
}
