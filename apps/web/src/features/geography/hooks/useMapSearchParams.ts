"use client";

import { useCallback, useEffect, useState } from "react";

export type WorkbenchTab = "reconciliation" | "stations" | "sources";

function parseInitialParams(): {
  tab: WorkbenchTab;
  searchQuery: string;
  localityId: number | null;
} {
  if (typeof window === "undefined") {
    return { tab: "reconciliation", searchQuery: "", localityId: null };
  }
  const params = new URLSearchParams(window.location.search);
  const rawTab = params.get("tab");
  const tab: WorkbenchTab =
    rawTab === "stations" || rawTab === "sources" || rawTab === "reconciliation"
      ? rawTab
      : "reconciliation";
  const rawLocality = params.get("locality");
  const parsedLocality = rawLocality ? Number(rawLocality) : NaN;
  const localityId = Number.isInteger(parsedLocality) && parsedLocality > 0 ? parsedLocality : null;
  const searchQuery = params.get("q") ?? "";
  return { tab, searchQuery, localityId };
}

export function useMapSearchParams() {
  const [initial] = useState(parseInitialParams);
  const [activeTab, setActiveTabState] = useState<WorkbenchTab>(initial.tab);
  const [searchQuery, setSearchQueryState] = useState<string>(initial.searchQuery);

  const syncUrl = useCallback(
    (updates: { tab?: WorkbenchTab; q?: string; locality?: number | null }) => {
      if (typeof window === "undefined") return;
      const params = new URLSearchParams(window.location.search);
      if (updates.tab !== undefined) {
        if (updates.tab === "reconciliation") params.delete("tab");
        else params.set("tab", updates.tab);
      }
      if (updates.q !== undefined) {
        if (updates.q.trim()) params.set("q", updates.q);
        else params.delete("q");
      }
      if (updates.locality !== undefined) {
        if (updates.locality === null) params.delete("locality");
        else params.set("locality", String(updates.locality));
      }
      const nextSearch = params.toString();
      const nextUrl = `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ""}`;
      window.history.replaceState(null, "", nextUrl);
    },
    []
  );

  const setActiveTab = useCallback(
    (tab: WorkbenchTab) => {
      setActiveTabState(tab);
      syncUrl({ tab });
    },
    [syncUrl]
  );

  const setSearchQuery = useCallback(
    (q: string) => {
      setSearchQueryState(q);
      syncUrl({ q });
    },
    [syncUrl]
  );

  const syncLocalityParam = useCallback(
    (localityId: number | null) => {
      syncUrl({ locality: localityId });
    },
    [syncUrl]
  );

  useEffect(() => {
    const onPopState = () => {
      const parsed = parseInitialParams();
      setActiveTabState(parsed.tab);
      setSearchQueryState(parsed.searchQuery);
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  return {
    initialLocalityId: initial.localityId,
    activeTab,
    setActiveTab,
    searchQuery,
    setSearchQuery,
    syncLocalityParam,
  };
}

