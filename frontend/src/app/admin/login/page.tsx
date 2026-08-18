"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import AuthLayout from "@/components/AuthLayout";
import api, { apiErrorMessage } from "@/lib/api";
import { setTokens } from "@/lib/auth";
import { useToast } from "@/components/Toast";
import { useAuth } from "@/lib/AuthContext";

export default function AdminLoginPage() {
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
      const resp = await api.post("/api/auth/admin/login/", { email, password });
      setTokens(resp.data.access, resp.data.refresh);
      await refresh();
      show("Welcome, admin.", "success");
      router.push("/admin/dashboard");
    } catch (err) {
      setError(apiErrorMessage(err, "Invalid admin credentials."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title="Admin Login" subtitle="Restricted access for platform administrators.">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Admin Email</label>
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
          {loading ? "Signing in..." : "Sign In as Admin"}
        </button>
      </form>
    </AuthLayout>
  );
}
