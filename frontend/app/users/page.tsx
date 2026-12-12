"use client";

import { FormEvent, useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { API_BASE, UserRole } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function UsersPage() {
  const { session, isAdmin } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("ANALYST");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    if (!session) return;
    setStatusMsg(null);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/users`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ username, password, role }),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      setStatusMsg(`Created user '${username}' with role ${role}.`);
      setUsername("");
      setPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create user");
    }
  };

  return (
    <AppShell title="Users and Roles">
      {!isAdmin ? (
        <div className="p-4 rounded border border-red-500/40 bg-red-500/10 text-red-300 text-xs">
          403 Forbidden: Only ADMIN users can manage accounts.
        </div>
      ) : (
        <form
          onSubmit={(e) => void onCreate(e)}
          className="max-w-md p-4 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] space-y-3 text-xs"
        >
          <div className="text-sm font-semibold">Create User Account</div>
          {statusMsg && (
            <div className="p-2 rounded border border-green-500/40 bg-green-500/10 text-green-300">
              {statusMsg}
            </div>
          )}
          {error && (
            <div className="p-2 rounded border border-red-500/40 bg-red-500/10 text-red-300">
              {error}
            </div>
          )}
          <div>
            <label className="block text-[var(--text-muted)] mb-1">
              Username
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-3 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)]"
            />
          </div>
          <div>
            <label className="block text-[var(--text-muted)] mb-1">
              Password (min 8 chars)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)]"
            />
          </div>
          <div>
            <label className="block text-[var(--text-muted)] mb-1">Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as UserRole)}
              className="w-full px-3 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)]"
            >
              <option value="ANALYST">ANALYST</option>
              <option value="APPROVER">APPROVER</option>
              <option value="VIEWER">VIEWER</option>
              <option value="ADMIN">ADMIN</option>
            </select>
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded bg-[#4C8DFF] hover:bg-[#3B7AE8] text-white font-medium"
          >
            Create User
          </button>
        </form>
      )}
    </AppShell>
  );
}
