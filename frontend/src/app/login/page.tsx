"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import AuthLayout from "@/components/AuthLayout";
import api, { apiErrorMessage } from "@/lib/api";
import { setTokens } from "@/lib/auth";
import { useToast } from "@/components/Toast";
import { useAuth } from "@/lib/AuthContext";

const FEATURES: string[] = [
  "Data-driven topic modeling",
  "Trend & growth analysis",
  "Explainable AI (SHAP/LIME)",
];

function LoginHighlights() {
  return (
    <div>
      <span className="inline-block rounded-full bg-white/10 px-3 py-1 text-xs font-semibold tracking-wide text-teal-200">
        EXCLUSIVE RESEARCH MINING FOR MACHINE LEARNING
      </span>
      <h2 className="mt-4 text-3xl font-bold leading-tight text-white">
        Turn ML papers into research direction.
      </h2>
      <p className="mt-3 text-teal-100">
        Upload or fetch arXiv papers — get topics, trends, and explainable insights automatically.
      </p>
      <ul className="mt-5 space-y-2">
        {FEATURES.map((f) => (
          <li key={f} className="flex items-center gap-2 text-sm font-medium text-white">
            <span className="h-1.5 w-1.5 flex-none rounded-full bg-teal-400" />
            {f}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function LoginPage() {
  const router = useRouter();
  const { show } = useToast();
  const { refresh } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const resp = await api.post("/api/auth/login/", { email, password });
      setTokens(resp.data.access, resp.data.refresh);
      await refresh();
      show("Welcome back!", "success");
      router.push("/dashboard");
    } catch (err) {
      setError(apiErrorMessage(err, "Invalid email or password."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout
      title="Researcher Login"
      subtitle="Sign in to access your research analyses."
      highlights={<LoginHighlights />}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Email</label>
          <input
            type="email"
            required
            className="input focus:!border-teal-500 focus:!ring-teal-500"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div>
          <label className="label">Password</label>
          <input
            type="password"
            required
            className="input focus:!border-teal-500 focus:!ring-teal-500"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        {error && <p className="text-sm text-rose-600">{error}</p>}
        <button type="submit" className="btn-primary w-full !bg-teal-600 hover:!bg-teal-500" disabled={loading}>
          {loading ? "Signing in..." : "Sign In"}
        </button>
      </form>
      <div className="mt-6 flex items-center justify-between text-sm">
        <Link href="/register" className="text-teal-700 hover:underline">
          Create an account
        </Link>
        <Link href="/admin/login" className="text-slate-500 hover:underline">
          Admin login
        </Link>
      </div>
    </AuthLayout>
  );
}
