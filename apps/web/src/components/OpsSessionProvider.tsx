"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { fetchSessionActor, loginOps, logoutOps } from "@/lib/api-client";
import type { SessionActorResponse } from "@/types/api";

interface OpsSessionContextValue {
  session: SessionActorResponse | null;
  loading: boolean;
  refreshSession: () => Promise<void>;
  signIn: (username: string, password: string) => Promise<SessionActorResponse>;
  signOut: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
}

const OpsSessionContext = createContext<OpsSessionContextValue | null>(null);

export function OpsSessionProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<SessionActorResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshSession = useCallback(async () => {
    try {
      const data = await fetchSessionActor();
      setSession(data);
    } catch {
      setSession(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const signIn = useCallback(async (username: string, password: string) => {
    const res = await loginOps({ username, password });
    setSession(res);
    return res;
  }, []);

  const signOut = useCallback(async () => {
    await logoutOps();
    await refreshSession();
  }, [refreshSession]);

  const hasPermission = useCallback(
    (perm: string) => {
      if (!session) return false;
      return session.permissions.includes(perm);
    },
    [session]
  );

  return (
    <OpsSessionContext.Provider
      value={{ session, loading, refreshSession, signIn, signOut, hasPermission }}
    >
      {children}
    </OpsSessionContext.Provider>
  );
}

export function useOpsSession(): OpsSessionContextValue {
  const ctx = useContext(OpsSessionContext);
  if (!ctx) {
    return {
      session: null,
      loading: false,
      refreshSession: async () => {},
      signIn: async () => {
        throw new Error("OpsSessionProvider missing");
      },
      signOut: async () => {},
      hasPermission: () => false,
    };
  }
  return ctx;
}

