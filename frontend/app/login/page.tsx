"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { z } from "zod";
import {
  AegisLogo,
  PRODUCT_NAME,
  PRODUCT_SUBTITLE,
} from "@/components/ui/aegis-logo";
import { useAuth } from "@/lib/auth-context";

const loginSchema = z.object({
  username: z.string().min(1, "Username is required"),
  password: z.string().min(1, "Password is required"),
});

export default function LoginPage() {
  const router = useRouter();
  const { session, login } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (session) {
      router.replace("/");
    }
  }, [session, router]);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const parsed = loginSchema.safeParse({ username, password });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid input");
      return;
    }

    setBusy(true);
    try {
      await login(parsed.data.username, parsed.data.password);
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#0B0E14] text-[#E6EAF0] flex items-center justify-center p-6">
      <div className="w-full max-w-sm border border-[#252D3A] bg-[#141923] rounded-md p-6 space-y-5">
        <div className="flex items-center gap-3">
          <AegisLogo size={28} />
          <div>
            <div className="text-base font-semibold tracking-wide">
              {PRODUCT_NAME}
            </div>
            <div className="text-xs text-[#98A2B3]">{PRODUCT_SUBTITLE}</div>
          </div>
        </div>

        <form onSubmit={(e) => void onSubmit(e)} className="space-y-4">
          {error && (
            <div className="p-2.5 rounded border border-red-500/40 bg-red-500/10 text-red-300 text-xs">
              {error}
            </div>
          )}
          <div>
            <label className="block text-xs text-[#98A2B3] mb-1.5">
              Username
            </label>
            <input
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-3 py-2 rounded border border-[#252D3A] bg-[#0B0E14] text-sm focus:outline-none focus:border-[#4C8DFF]"
            />
          </div>
          <div>
            <label className="block text-xs text-[#98A2B3] mb-1.5">
              Password
            </label>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 rounded border border-[#252D3A] bg-[#0B0E14] text-sm focus:outline-none focus:border-[#4C8DFF]"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-2 rounded bg-[#4C8DFF] hover:bg-[#3B7AE8] text-white text-sm font-medium disabled:opacity-50"
          >
            {busy ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </main>
  );
}
