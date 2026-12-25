import cornerBuilding from "../../assets/finbase-hq-corner.jpg";
import { PublicNavbar } from "../layout/PublicNavbar";

interface BenefitItem {
  icon: React.ReactNode;
  title: string;
  description: string;
}

interface AuthLayoutProps {
  navVariant: "signup" | "signin";
  badge: string;
  heading: React.ReactNode;
  description: string;
  benefits: BenefitItem[];
  children: React.ReactNode;
}

export function AuthLayout({
  navVariant,
  badge,
  heading,
  description,
  benefits,
  children,
}: AuthLayoutProps) {
  return (
    <div className="min-h-dvh flex flex-col bg-[#F7FAFF] relative overflow-x-clip">
      <PublicNavbar variant={navVariant} />

      {/* Subtle corporate geometric accent shapes matching reference screenshots */}
      <div
        className="pointer-events-none absolute -right-24 top-28 h-[420px] w-[420px] rounded-full bg-[#E3EEFF]/60 blur-3xl"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute -left-24 bottom-16 h-[320px] w-[320px] rounded-full bg-[#E3EEFF]/50 blur-3xl"
        aria-hidden="true"
      />

      <main className="relative flex-1 mx-auto flex w-full max-w-7xl items-center px-4 py-10 sm:px-6 lg:px-8 lg:py-12">
        <div className="grid w-full items-center gap-10 lg:grid-cols-12 lg:gap-12">
          {/* Left column: branding, value props, building visual */}
          <div className="lg:col-span-6 space-y-6">
            <span className="inline-flex rounded-full bg-[#E6F0FF] px-3.5 py-1.5 text-xs font-semibold text-[#0A52CC]">
              {badge}
            </span>

            <h1 className="text-4xl font-bold tracking-tight text-[#0B1D3A] sm:text-[46px] sm:leading-[1.12]">
              {heading}
            </h1>

            <p className="max-w-md text-base leading-7 text-slate-600">{description}</p>

            <ul className="space-y-4 pt-1">
              {benefits.map((b) => (
                <li key={b.title} className="flex items-start gap-3.5">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#EAF2FF] text-[#0A52CC]">
                    {b.icon}
                  </div>
                  <div>
                    <p className="text-sm font-bold text-[#0B1D3A]">{b.title}</p>
                    <p className="text-xs leading-5 text-slate-600">{b.description}</p>
                  </div>
                </li>
              ))}
            </ul>

            <div className="relative mt-6 overflow-hidden rounded-2xl border border-[#DCE8FA] bg-white shadow-sm max-w-md">
              <img
                src={cornerBuilding}
                alt="FinBase corporate building"
                className="h-44 w-full object-cover object-center sm:h-52"
              />
              <div
                className="pointer-events-none absolute inset-0"
                style={{
                  background:
                    "linear-gradient(180deg, rgba(247,250,255,0) 65%, rgba(247,250,255,0.4) 100%)",
                }}
              />
            </div>
          </div>

          {/* Right column: elevated white auth card */}
          <div className="lg:col-span-6 flex justify-center lg:justify-end">
            <div className="w-full max-w-[460px] rounded-3xl border border-[#E2EAF6] bg-white p-7 shadow-[0_18px_50px_rgba(11,29,58,0.08)] sm:p-9">
              {children}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
