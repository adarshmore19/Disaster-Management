"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiClientError, fetchLocalityDetail } from "@/lib/api-client";
import type { LocalityDetailResponse } from "@/types/api";

export function useLocalityDetail(initialLocalityId: number | null = null) {
  const [selectedLocalityId, setSelectedLocalityId] = useState<number | null>(initialLocalityId);
  const [selectedDetail, setSelectedDetail] = useState<LocalityDetailResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);

  const cacheRef = useRef<Map<number, LocalityDetailResponse>>(new Map());
  const abortRef = useRef<AbortController | null>(null);

  const selectLocality = useCallback(async (localityId: number, options?: { bypassCache?: boolean }) => {
    setSelectedLocalityId(localityId);
    setDetailError(null);

    if (!options?.bypassCache) {
      const cached = cacheRef.current.get(localityId);
      if (cached) {
        abortRef.current?.abort();
        setSelectedDetail(cached);
        setDetailLoading(false);
        return;
      }
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setDetailLoading(true);
    try {
      const detail = await fetchLocalityDetail(localityId, undefined, controller.signal);
      if (controller.signal.aborted) return;
      cacheRef.current.set(localityId, detail);
      setSelectedDetail(detail);
    } catch (err) {
      if (controller.signal.aborted) return;
      if (err instanceof ApiClientError && err.code === "aborted") return;
      setDetailError(
        err instanceof ApiClientError
          ? err.message
          : "Unable to load selected locality polygon details."
      );
      setSelectedDetail(null);
    } finally {
      if (!controller.signal.aborted) {
        setDetailLoading(false);
      }
    }
  }, []);

  const invalidateLocality = useCallback((localityId: number) => {
    cacheRef.current.delete(localityId);
  }, []);

  useEffect(() => {
    if (initialLocalityId !== null) {
      void selectLocality(initialLocalityId);
    }
    return () => {
      abortRef.current?.abort();
    };
  }, [initialLocalityId, selectLocality]);

  return {
    selectedLocalityId,
    selectedDetail,
    detailLoading,
    detailError,
    selectLocality,
    invalidateLocality,
  };
}

