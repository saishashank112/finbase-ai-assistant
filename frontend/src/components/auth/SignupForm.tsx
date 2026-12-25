import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle, CheckCircle2, Loader2, Mail, User } from "lucide-react";
import { FinBaseLogo } from "../common/FinBaseLogo";
import { FormField } from "./FormField";
import { PasswordInput } from "./PasswordInput";
import { useAuth } from "../../contexts/AuthContext";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

function checkStrength(pw: string) {
  return {
    length: pw.length >= 8,
    upper: /[A-Z]/.test(pw),
    lower: /[a-z]/.test(pw),
    number: /\d/.test(pw),
  };
}

export function SignupForm() {
  const { signup } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [termsAccepted, setTermsAccepted] = useState(false);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const strength = checkStrength(password);

  const validate = (): boolean => {
    const next: Record<string, string> = {};
    if (fullName.trim().length < 2) {
      next.fullName = "Please enter your full name (at least 2 characters).";
    }
    if (!EMAIL_RE.test(email.trim())) {
      next.email = "Please enter a valid email address.";
    }
    if (!strength.length || !strength.upper || !strength.lower || !strength.number) {
      next.password =
        "Use at least 8 characters with uppercase, lowercase, and a number.";
    }
    if (confirmPassword !== password) {
      next.confirmPassword = "Passwords do not match.";
    }
    if (!termsAccepted) {
      next.terms = "Please agree to the Terms of Service and Privacy Policy.";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setServerError(null);
    setSuccessMsg(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      await signup({
        full_name: fullName.trim(),
        email: email.trim().toLowerCase(),
        password,
        confirm_password: confirmPassword,
        terms_accepted: termsAccepted,
      });
      setSuccessMsg("Account created! Redirecting to your FinBase dashboard...");
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setServerError(
        err instanceof Error ? err.message : "Could not create your account. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-4">
      <div className="text-center mb-5">
        <div className="flex justify-center mb-3">
          <FinBaseLogo size="lg" />
        </div>
        <h2 className="text-2xl font-bold text-[#0B1D3A]">Create Your Account</h2>
        <p className="mt-1 text-sm text-slate-600">Join FinBase and get started in minutes.</p>
      </div>

      {serverError && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{serverError}</span>
        </div>
      )}

      {successMsg && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs text-emerald-800"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          <span>{successMsg}</span>
        </div>
      )}

      <FormField
        id="signup-fullname"
        label="Full Name"
        error={errors.fullName}
        icon={<User className="h-4 w-4" />}
      >
        <input
          id="signup-fullname"
          name="fullName"
          type="text"
          autoComplete="name"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          placeholder="Enter your full name"
          disabled={submitting}
          aria-invalid={Boolean(errors.fullName)}
          className={`w-full rounded-xl border bg-white py-2.5 pl-10 pr-4 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:outline-none focus:ring-2 disabled:bg-slate-50 ${
            errors.fullName
              ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/20"
              : "border-[#D4DFEE] focus:border-[#0A52CC] focus:ring-[#0A52CC]/20"
          }`}
        />
      </FormField>

      <FormField
        id="signup-email"
        label="Email Address"
        error={errors.email}
        icon={<Mail className="h-4 w-4" />}
      >
        <input
          id="signup-email"
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter your email address"
          disabled={submitting}
          aria-invalid={Boolean(errors.email)}
          className={`w-full rounded-xl border bg-white py-2.5 pl-10 pr-4 text-sm text-[#0B1D3A] placeholder:text-slate-400 focus:outline-none focus:ring-2 disabled:bg-slate-50 ${
            errors.email
              ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/20"
              : "border-[#D4DFEE] focus:border-[#0A52CC] focus:ring-[#0A52CC]/20"
          }`}
        />
      </FormField>

      <div className="space-y-1.5">
        <label htmlFor="signup-password" className="block text-sm font-semibold text-[#0B1D3A]">
          Password
        </label>
        <PasswordInput
          id="signup-password"
          name="password"
          value={password}
          onChange={setPassword}
          placeholder="Create a password"
          autoComplete="new-password"
          hasError={Boolean(errors.password)}
          disabled={submitting}
        />
        {password && (
          <div className="flex flex-wrap gap-x-3 gap-y-1 pt-1 text-[11px]">
            <span className={strength.length ? "text-emerald-700 font-medium" : "text-slate-400"}>
              8+ chars
            </span>
            <span className={strength.upper ? "text-emerald-700 font-medium" : "text-slate-400"}>
              Uppercase
            </span>
            <span className={strength.lower ? "text-emerald-700 font-medium" : "text-slate-400"}>
              Lowercase
            </span>
            <span className={strength.number ? "text-emerald-700 font-medium" : "text-slate-400"}>
              Number
            </span>
          </div>
        )}
        {errors.password && (
          <p role="alert" className="text-xs font-medium text-rose-600">
            {errors.password}
          </p>
        )}
      </div>

      <div className="space-y-1.5">
        <label
          htmlFor="signup-confirm-password"
          className="block text-sm font-semibold text-[#0B1D3A]"
        >
          Confirm Password
        </label>
        <PasswordInput
          id="signup-confirm-password"
          name="confirmPassword"
          value={confirmPassword}
          onChange={setConfirmPassword}
          placeholder="Confirm your password"
          autoComplete="new-password"
          hasError={Boolean(errors.confirmPassword)}
          disabled={submitting}
        />
        {errors.confirmPassword && (
          <p role="alert" className="text-xs font-medium text-rose-600">
            {errors.confirmPassword}
          </p>
        )}
      </div>

      <div className="space-y-1 pt-1">
        <label className="flex items-start gap-2.5 text-xs text-slate-600 cursor-pointer">
          <input
            id="signup-terms"
            type="checkbox"
            checked={termsAccepted}
            onChange={(e) => setTermsAccepted(e.target.checked)}
            disabled={submitting}
            className="mt-0.5 h-4 w-4 rounded border-slate-300 text-[#0A52CC] focus:ring-[#0A52CC]"
          />
          <span>
            I agree to the{" "}
            <a href="#terms" className="font-semibold text-[#0A52CC] hover:underline">
              Terms of Service
            </a>{" "}
            and{" "}
            <a href="#privacy" className="font-semibold text-[#0A52CC] hover:underline">
              Privacy Policy
            </a>
          </span>
        </label>
        {errors.terms && (
          <p role="alert" className="text-xs font-medium text-rose-600">
            {errors.terms}
          </p>
        )}
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A52CC] px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-[#083F9E] disabled:bg-blue-400 transition-colors"
      >
        {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
        {submitting ? "Creating Account..." : "Create Account"}
      </button>

      <p className="pt-2 text-center text-xs text-slate-600">
        Already have an account?{" "}
        <Link to="/signin" className="font-semibold text-[#0A52CC] hover:underline">
          Sign In
        </Link>
      </p>
    </form>
  );
}
