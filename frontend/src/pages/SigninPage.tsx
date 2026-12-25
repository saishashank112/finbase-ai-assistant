import { Layers, ShieldCheck, Zap } from "lucide-react";
import { AuthLayout } from "../components/auth/AuthLayout";
import { SigninForm } from "../components/auth/SigninForm";

export function SigninPage() {
  return (
    <AuthLayout
      navVariant="signin"
      badge="FinBase Customer Portal"
      heading={
        <>
          Sign In to Your <span className="text-[#0A52CC]">FinBase</span> Account
        </>
      }
      description="Continue your support conversations, inspect policy citations, and explore financial service guidelines."
      benefits={[
        {
          icon: <ShieldCheck className="h-5 w-5" />,
          title: "Secure & Private",
          description: "Protected by hashed sessions and HttpOnly cookies",
        },
        {
          icon: <Zap className="h-5 w-5" />,
          title: "Quick Access",
          description: "Continue your conversations and get instant help",
        },
        {
          icon: <Layers className="h-5 w-5" />,
          title: "Policy-Based Answers",
          description: "Reliable information from official FinBase documents",
        },
      ]}
    >
      <SigninForm />
    </AuthLayout>
  );
}
