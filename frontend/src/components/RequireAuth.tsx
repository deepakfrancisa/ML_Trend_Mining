"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/AuthContext";

export default function RequireAuth({
  children,
  adminOnly = false,
}: {
  children: React.ReactNode;
  adminOnly?: boolean;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace(adminOnly ? "/admin/login" : "/login");
      return;
    }
    if (adminOnly && user.role !== "admin") {
      router.replace("/dashboard");
    }
    if (!adminOnly && user.role === "admin") {
      router.replace("/admin/dashboard");
    }
  }, [user, loading, adminOnly, router]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center text-slate-500">
        Loading...
      </div>
    );
  }

  if (adminOnly && user.role !== "admin") return null;
  if (!adminOnly && user.role === "admin") return null;

  return <>{children}</>;
}
