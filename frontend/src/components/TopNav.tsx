"use client";

import Link from "next/link";
import { useState } from "react";
import { useAuth } from "@/lib/AuthContext";

export default function TopNav() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
      <Link href="/dashboard" className="font-semibold text-brand-800">
        Research Mining Platform
      </Link>
      <div className="relative">
        <button
          onClick={() => setOpen((o) => !o)}
          className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-sm text-slate-700 hover:bg-slate-100"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand-800 text-xs font-semibold text-white">
            {user?.name?.[0]?.toUpperCase() ?? "?"}
          </span>
          <span className="hidden sm:inline">{user?.name}</span>
        </button>
        {open && (
          <div className="absolute right-0 mt-2 w-48 rounded-lg border border-slate-200 bg-white py-1 shadow-lg">
            <div className="border-b border-slate-100 px-3 py-2 text-xs text-slate-500">{user?.email}</div>
            <button
              onClick={logout}
              className="block w-full px-3 py-2 text-left text-sm text-rose-600 hover:bg-rose-50"
            >
              Logout
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
