import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import { BrandMark } from "../components/BrandMark";
import { ErrorBanner } from "../components/ErrorBanner";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setSubmitting(true);
    try {
      await register(email.trim(), password);
      navigate("/app", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-4">
      <BrandMark className="mb-8" />
      <h1 className="text-2xl font-semibold">Create an account</h1>
      <p className="mt-1 text-sm text-mist-400">Scans and reports stay isolated to your account.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        {error ? <ErrorBanner message={error} /> : null}
        <label className="block text-sm">
          Email
          <input
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-800 px-3 py-2"
            required
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-800 px-3 py-2"
            required
          />
        </label>
        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-sm bg-copper-500 py-2 text-sm font-medium text-ink-950 disabled:opacity-60"
        >
          {submitting ? "Creating account…" : "Register"}
        </button>
      </form>
      <p className="mt-6 text-sm text-mist-400">
        Already registered?{" "}
        <Link to="/login" className="text-copper-400">
          Sign in
        </Link>
      </p>
    </div>
  );
}