import { useNavigate } from "react-router-dom";
import { PublicNavbar } from "../components/layout/PublicNavbar";
import { PublicFooter } from "../components/layout/PublicFooter";
import { HeroSection } from "../components/landing/HeroSection";
import { ServiceCategories } from "../components/landing/ServiceCategories";
import { HowItWorks } from "../components/landing/HowItWorks";
import { FeaturesSection } from "../components/landing/FeaturesSection";
import { WhyFinBase } from "../components/landing/WhyFinBase";
import { SupportTopics } from "../components/landing/SupportTopics";
import { Testimonials } from "../components/landing/Testimonials";
import { FinalCTA } from "../components/landing/FinalCTA";

export function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-dvh flex flex-col bg-white text-[#0B1D3A]">
      <PublicNavbar
        variant="landing"
        onSearchClick={() => navigate("/knowledge-base")}
      />
      <main className="flex-1">
        <HeroSection />
        <ServiceCategories />
        <HowItWorks />
        <FeaturesSection />
        <WhyFinBase />
        <SupportTopics />
        <Testimonials />
        <FinalCTA />
      </main>
      <PublicFooter />
    </div>
  );
}
