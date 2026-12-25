import { Layers, ShieldCheck, Zap } from "lucide-react";
import { AuthLayout } from "../components/auth/AuthLayout";
import { SignupForm } from "../components/auth/SignupForm";

export function SignupPage() {
  return (
    <AuthLayout
      navVariant="signup"
      badge="Create Your FinBase Account"
      heading="Join FinBase"
      description="Get instant, reliable support for your banking, cards, loans, payments, deposits, and more."
      benefits={[
        {
          icon: <Zap className="h-5 w-5" />,
          title: "Quick Access",
          description: "Get answers and policy details in seconds",
        },
        {
          icon: <ShieldCheck className="h-5 w-5" />,
          title: "Secure & Private",
          description: "Passwords are salted and PBKDF2-hashed on the server",
        },
        {
          icon: <Layers className="h-5 w-5" />,
          title: "All in One Place",
          description: "Support across all six official FinBase policy documents",
        },
      ]}
    >
      <SignupForm />
    </AuthLayout>
  );
}
