import { Star } from "lucide-react";

const SAMPLE_TESTIMONIALS = [
  {
    initial: "R",
    name: "Ravi K.",
    role: "Savings Account Scenario",
    quote:
      "“Very helpful and quick. I got the exact policy details I was looking for.”",
  },
  {
    initial: "S",
    name: "Sneha M.",
    role: "Credit Card Scenario",
    quote:
      "“The answers are clear and always include the relevant document reference.”",
  },
  {
    initial: "A",
    name: "Arjun P.",
    role: "Personal Loan Scenario",
    quote:
      "“Great experience! It explains policies in a simple and easy-to-understand way.”",
  },
];

export function Testimonials() {
  return (
    <section className="bg-white py-12 lg:py-16">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          <div className="inline-flex items-center gap-3">
            <span className="h-px w-10 bg-[#BFD5F5]" aria-hidden="true" />
            <h2 className="text-2xl font-bold tracking-tight text-[#0B1D3A] sm:text-3xl">
              What Our Users Say
            </h2>
            <span className="h-px w-10 bg-[#BFD5F5]" aria-hidden="true" />
          </div>
          <p className="mt-2 inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-0.5 text-[11px] font-medium text-slate-500">
            Sample Preview Quotes &mdash; Illustrative UI Content (Not Verified Customer Reviews)
          </p>
        </div>

        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {SAMPLE_TESTIMONIALS.map((item) => (
            <figure
              key={item.name}
              className="rounded-2xl border border-[#E2EAF6] bg-white p-6 shadow-[0_6px_22px_rgba(11,29,58,0.04)]"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#EEF5FF] text-sm font-bold text-[#0A52CC]">
                    {item.initial}
                  </div>
                  <div>
                    <figcaption className="text-sm font-bold text-[#0B1D3A]">{item.name}</figcaption>
                    <p className="text-xs text-slate-500">{item.role}</p>
                  </div>
                </div>
                <div className="flex items-center gap-0.5 text-amber-400" aria-label="Sample 5 star illustration">
                  {[0, 1, 2, 3, 4].map((n) => (
                    <Star key={n} className="h-3.5 w-3.5 fill-current" />
                  ))}
                </div>
              </div>
              <blockquote className="mt-4 text-sm leading-6 text-slate-700">{item.quote}</blockquote>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
