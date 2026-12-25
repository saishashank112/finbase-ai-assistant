import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle, Info, Loader2, Mail } from "lucide-react";
import { FinBaseLogo } from "../common/FinBaseLogo";
import { FormField } from "./FormField";
import { PasswordInput } from "./PasswordInput";
import { useAuth } from "../../contexts/AuthContext";
import { apiService } from "../../services/apiService";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function SigninForm() {
  const { signin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTarget = (location.state as { from?: string } | null)?.from || "/dashboard";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const validate = (): boolean => {
    const next: Record<string, string> = {};
    if (!EMAIL_RE.test(email.trim())) {
      next.email = "Please enter a valid email address.";
    }
    if (!password) {
      next.password = "Please enter your password.";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setServerError(null);
    setInfoMsg(null);
    if (!validate()) return;

    setSubmitting(true);
    try {
      await signin({
        email: email.trim().toLowerCase(),
        password,
        remember_me: rememberMe,
      });
      navigate(redirectTarget, { replace: true });
    } catch (err) {
      setServerError(
        err instanceof Error ? err.message : "Invalid email or password. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgotPassword = async () => {
    setServerError(null);
    setInfoMsg(null);
    if (!EMAIL_RE.test(email.trim())) {
      setInfoMsg(
        "Password reset emails are not configured in this environment yet. Enter your email or contact FinBase Support.",
      );
      return;
    }
    try {
      await apiService.forgotPassword(email.trim());
    } catch (err) {
      setInfoMsg(
        err instanceof Error
          ? err.message
          : "Password reset is not configured in this environment yet.",
      );
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-4">
      <div className="text-center mb-6">
        <div className="flex justify-center mb-3">
          <FinBaseLogo size="lg" />
        </div>
        <h2 className="text-2xl font-bold text-[#0B1D3A]">Sign In to FinBase</h2>
        <p className="mt-1 text-sm text-slate-600">
          Access your account and get grounded support
        </p>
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

      {infoMsg && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-xl border border-blue-200 bg-blue-50 px-3.5 py-2.5 text-xs text-blue-900"
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
          <span>{infoMsg}</span>
        </div>
      )}

      <FormField
        id="signin-email"
        label="Email Address"
        error={errors.email}
        icon={<Mail className="h-4 w-4" />}
      >
        <input
          id="signin-email"
          name="email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Enter your email"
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
        <label htmlFor="signin-password" className="block text-sm font-semibold text-[#0B1D3A]">
          Password
        </label>
        <PasswordInput
          id="signin-password"
          name="password"
          value={password}
          onChange={setPassword}
          placeholder="Enter your password"
          autoComplete="current-password"
          hasError={Boolean(errors.password)}
          disabled={submitting}
        />
        {errors.password && (
          <p role="alert" className="text-xs font-medium text-rose-600">
            {errors.password}
          </p>
        )}
      </div>

      <div className="flex items-center justify-between pt-0.5 text-xs">
        <label className="flex items-center gap-2 text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={rememberMe}
            onChange={(e) => setRememberMe(e.target.checked)}
            disabled={submitting}
            className="h-4 w-4 rounded border-slate-300 text-[#0A52CC] focus:ring-[#0A52CC]"
          />
          Remember me
        </label>
        <button
          type="button"
          onClick={handleForgotPassword}
          className="font-semibold text-[#0A52CC] hover:underline"
        >
          Forgot password?
        </button>
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A3D91] px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-[#082F72] disabled:bg-blue-400 transition-colors"
      >
        {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
        {submitting ? "Signing In..." : "Sign In"}
      </button>

      <div className="relative py-2">
        <div className="absolute inset-0 flex items-center" aria-hidden="true">
          <div className="w-full border-t border-slate-200" />
        </div>
        <div className="relative flex justify-center">
          <span className="bg-white px-3 text-xs text-slate-400">or</span>
        </div>
      </div>

      <Link
        to="/signup"
        className="flex w-full items-center justify-center rounded-xl border border-[#CBD8EC] bg-white px-4 py-2.5 text-sm font-semibold text-[#0B3C91] hover:bg-[#F0F6FF] hover:border-[#0A52CC] transition-colors"
      >
        Create a New Account
      </Link>
    </form>
  );
}
