"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useMemo,
  useState,
  useSyncExternalStore,
} from "react";
import { api, AuthSession, UserRole } from "@/lib/api";

interface AuthContextValue {
  session: AuthSession | null;
  ready: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  canAnalyze: boolean;
  canApprove: boolean;
  isAdmin: boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const STORAGE_KEY = "aegis_auth_session";

const SESSION_CHANGED = "aegis-session-changed";

function subscribeToSession(callback: () => void) {
  window.addEventListener(SESSION_CHANGED, callback);
  return () => window.removeEventListener(SESSION_CHANGED, callback);
}

function readSession() {
  try {
    return sessionStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            retry: 1,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  const stored = useSyncExternalStore(subscribeToSession, readSession, () => undefined);
  const ready = stored !== undefined;
  const session = useMemo(() => {
    try {
      const parsed = stored ? JSON.parse(stored) as AuthSession : null;
      return parsed?.token && parsed?.username && parsed?.role ? parsed : null;
    } catch {
      return null;
    }
  }, [stored]);

  const login = useCallback(async (username: string, password: string) => {
    const auth = await api.login(username, password);
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(auth));
    window.dispatchEvent(new Event(SESSION_CHANGED));
  }, []);

  const logout = useCallback(() => {
    sessionStorage.removeItem(STORAGE_KEY);
    queryClient.clear();
    window.dispatchEvent(new Event(SESSION_CHANGED));
  }, [queryClient]);

  const role: UserRole | undefined = session?.role;
  const canAnalyze = role === "ADMIN" || role === "ANALYST";
  const canApprove = role === "ADMIN" || role === "APPROVER";
  const isAdmin = role === "ADMIN";

  return (
    <QueryClientProvider client={queryClient}>
      <AuthContext.Provider
        value={{ session, ready, login, logout, canAnalyze, canApprove, isAdmin }}
      >
        {children}
      </AuthContext.Provider>
    </QueryClientProvider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside Providers");
  return ctx;
}
