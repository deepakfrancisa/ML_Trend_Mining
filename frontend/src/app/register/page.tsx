"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import AuthLayout from "@/components/AuthLayout";
import api, { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/Toast";

const DESIGNATIONS: { value: string; label: string }[] = [
  { value: "student", label: "Student" },
  { value: "scholar", label: "Scholar" },
  { value: "assistant_professor", label: "Assistant Professor" },
  { value: "associate_professor", label: "Associate Professor" },
  { value: "dean", label: "Dean" },
  { value: "hod", label: "Head of the Department" },
];

export default function RegisterPage() {
  const router = useRouter();
  const { show } = useToast();
  const [form, setForm] = useState({
    name: "",
    designation: "",
    institution: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function update<K extends keyof typeof form>(key: K, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function validate(): string | null {
    if (!form.name.trim()) return "Name is required.";
    if (!form.designation) return "Please select a designation.";
    if (!form.institution.trim()) return "Institution is required.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) return "Enter a valid email address.";
    if (form.password.length < 8) return "Password must be at least 8 characters.";
    if (form.password !== form.confirm_password) return "Passwords do not match.";
    return null;
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }
    setError(null);
    setLoading(true);
    try {
      await api.post("/api/auth/register/", form);
      show("Registration successful. Please log in.", "success");
      router.push("/login");
    } catch (err) {
      setError(apiErrorMessage(err, "Registration failed. Please check your details."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title="Create Your Account" subtitle="Register to start mining research trends.">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Name</label>
          <input className="input focus:!border-teal-500 focus:!ring-teal-500" required value={form.name} onChange={(e) => update("name", e.target.value)} />
        </div>
        <div>
          <label className="label">Designation</label>
          <select
            className="input focus:!border-teal-500 focus:!ring-teal-500"
            required
            value={form.designation}
            onChange={(e) => update("designation", e.target.value)}
          >
            <option value="">Select designation</option>
            {DESIGNATIONS.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Institution</label>
          <input
            className="input focus:!border-teal-500 focus:!ring-teal-500"
            required
            value={form.institution}
            onChange={(e) => update("institution", e.target.value)}
          />
        </div>
        <div>
          <label className="label">Email</label>
          <input
            type="email"
            className="input focus:!border-teal-500 focus:!ring-teal-500"
            required
            value={form.email}
            onChange={(e) => update("email", e.target.value)}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="label">Password</label>
            <input
              type="password"
              className="input focus:!border-teal-500 focus:!ring-teal-500"
              required
              value={form.password}
              onChange={(e) => update("password", e.target.value)}
            />
          </div>
          <div>
            <label className="label">Confirm Password</label>
            <input
              type="password"
              className="input focus:!border-teal-500 focus:!ring-teal-500"
              required
              value={form.confirm_password}
              onChange={(e) => update("confirm_password", e.target.value)}
            />
          </div>
        </div>
        {error && <p className="text-sm text-rose-600">{error}</p>}
        <button type="submit" className="btn-primary w-full !bg-teal-600 hover:!bg-teal-500" disabled={loading}>
          {loading ? "Creating account..." : "Register"}
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link href="/login" className="text-teal-700 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
