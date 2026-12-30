"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { RefreshIcon } from "@/components/Icons";
import { ApiClientError, fetchRainfallObservations } from "@/lib/api-client";
import type { WeatherObservationItem } from "@/types/api";

export interface WeatherChartProps {
  localityId?: number;
  startDate?: string;
  endDate?: string;
}

interface DailyRainfallPoint {
  date: string;
  rainfallMm: number;
  sourceDataset: string;
}

export function WeatherChart({ localityId, startDate, endDate }: WeatherChartProps) {
  const [observations, setObservations] = useState<WeatherObservationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showTable, setShowTable] = useState(false);

  const abortRef = useRef<AbortController | null>(null);

  const loadRainfall = useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);

    try {
      const response = await fetchRainfallObservations(
        {
          locality_id: localityId,
          start_date: startDate,
          end_date: endDate,
          limit: 100,
        },
        undefined,
        controller.signal
      );
      if (controller.signal.aborted) return;
      setObservations(response.items);
    } catch (err) {
      if (controller.signal.aborted) return;
      if (err instanceof ApiClientError && err.code === "aborted") return;
      setError(err instanceof Error ? err.message : "Failed to load rainfall observations");
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
      }
    }
  }, [localityId, startDate, endDate]);

  useEffect(() => {
    void loadRainfall();
    return () => {
      abortRef.current?.abort();
    };
  }, [loadRainfall]);

  const chartData = useMemo<DailyRainfallPoint[]>(() => {
    const grouped = new Map<string, { total: number; source: string }>();
    for (const obs of observations) {
      const dayKey = obs.observation_date.split("T")[0] ?? obs.observation_date;
      const prev = grouped.get(dayKey);
      const val = obs.value_mm ?? 0;
      grouped.set(dayKey, {
        total: (prev?.total ?? 0) + val,
        source: obs.source_dataset,
      });
    }
    return Array.from(grouped.entries())
      .sort(([dateA], [dateB]) => dateA.localeCompare(dateB))
      .map(([date, info]) => ({
        date,
        rainfallMm: info.total,
        sourceDataset: info.source,
      }));
  }, [observations]);

  const maxRainfall = useMemo(() => {
    let maxVal = 0;
    for (const pt of chartData) {
      if (pt.rainfallMm > maxVal) maxVal = pt.rainfallMm;
    }
    return Math.max(maxVal, 10);
  }, [chartData]);

  if (loading) {
    return (
      <div
        aria-busy="true"
        aria-label="Loading rainfall observations"
        className="rounded-[6px] border border-line bg-surface p-4"
      >
        <div className="h-4 w-48 rounded-[2px] bg-surface-muted" />
        <div className="mt-3 h-44 rounded-[4px] bg-surface-muted" />
      </div>
    );
  }

  if (error) {
    return (
      <div
        role="alert"
        className="flex flex-wrap items-center justify-between gap-3 rounded-[6px] border border-danger-border bg-danger-bg p-4 text-xs text-danger-fg"
      >
        <span>Error loading rainfall observations: {error}</span>
        <button
          type="button"
          onClick={() => void loadRainfall()}
          className="inline-flex min-h-[36px] items-center gap-1.5 rounded-[4px] border border-danger-border bg-surface-raised px-3 py-1.5 font-medium text-ink transition-colors hover:bg-surface-hover"
        >
          <RefreshIcon className="h-3.5 w-3.5" />
          <span>Retry</span>
        </button>
      </div>
    );
  }

  if (chartData.length === 0) {
    return (
      <div className="rounded-[6px] border border-line bg-surface p-4 text-xs text-ink-muted">
        <p className="font-medium text-ink">No rainfall observations recorded for this selection.</p>
        <p className="mt-1">
          Ingest IMD gridded or GPM IMERG rainfall datasets to populate daily precipitation bars.
        </p>
      </div>
    );
  }

  const chartWidth = 600;
  const chartHeight = 190;
  const padLeft = 44;
  const padRight = 16;
  const padTop = 16;
  const padBottom = 30;
  const plotWidth = chartWidth - padLeft - padRight;
  const plotHeight = chartHeight - padTop - padBottom;
  const barSlot = plotWidth / chartData.length;
  const barWidth = Math.max(4, Math.min(28, barSlot * 0.68));

  return (
    <section
      aria-label="Daily rainfall observations"
      className="rounded-[6px] border border-line bg-surface p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
        <div>
          <h3 className="font-display text-[15px] font-semibold text-ink">
            Daily Rainfall Observations (mm)
          </h3>
          <p className="font-mono text-[11px] tabular-nums text-ink-muted">
            {chartData.length} day(s) · Source: {chartData[0]?.sourceDataset ?? "Observed"}
          </p>
        </div>
        <button
          type="button"
          aria-expanded={showTable}
          onClick={() => setShowTable((prev) => !prev)}
          className="min-h-[36px] rounded-[4px] border border-line-strong bg-surface-raised px-2.5 py-1 font-mono text-[11px] text-ink transition-colors hover:bg-surface-hover"
        >
          {showTable ? "Chart View" : "Table View"}
        </button>
      </div>

      {showTable ? (
        <div className="mt-3 overflow-x-auto">
          <table className="min-w-full divide-y divide-line text-xs">
            <thead className="bg-surface-muted text-left font-mono text-[11px] uppercase text-ink-muted">
              <tr>
                <th scope="col" className="px-3 py-2">
                  Date
                </th>
                <th scope="col" className="px-3 py-2">
                  Rainfall (mm)
                </th>
                <th scope="col" className="px-3 py-2">
                  Source
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line font-mono tabular-nums">
              {chartData.map((pt) => (
                <tr key={pt.date}>
                  <td className="px-3 py-1.5 text-ink">{pt.date}</td>
                  <td className="px-3 py-1.5 text-ink">{pt.rainfallMm.toFixed(1)}</td>
                  <td className="px-3 py-1.5 text-ink-muted">{pt.sourceDataset}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="mt-3">
          <svg
            viewBox={`0 0 ${chartWidth} ${chartHeight}`}
            role="img"
            aria-label={`Daily rainfall bar chart over ${chartData.length} days`}
            className="h-52 w-full"
          >
            {/* Horizontal grid lines */}
            {[0, 0.5, 1].map((frac) => {
              const y = padTop + plotHeight * (1 - frac);
              const val = Math.round(maxRainfall * frac);
              return (
                <g key={frac}>
                  <line
                    x1={padLeft}
                    x2={chartWidth - padRight}
                    y1={y}
                    y2={y}
                    stroke="var(--border)"
                    strokeDasharray={frac === 0 ? undefined : "3 3"}
                    strokeWidth="1"
                  />
                  <text
                    x={padLeft - 6}
                    y={y + 3}
                    textAnchor="end"
                    fill="var(--fg-muted)"
                    fontSize="10"
                    fontFamily="var(--font-geist-mono), monospace"
                  >
                    {val}
                  </text>
                </g>
              );
            })}

            {/* Bars */}
            {chartData.map((pt, idx) => {
              const ratio = pt.rainfallMm / maxRainfall;
              const barHeight = Math.max(1, ratio * plotHeight);
              const x = padLeft + idx * barSlot + (barSlot - barWidth) / 2;
              const y = padTop + plotHeight - barHeight;
              const showLabel =
                chartData.length <= 8 || idx === 0 || idx === chartData.length - 1;
              return (
                <g key={pt.date}>
                  <rect
                    x={x}
                    y={y}
                    width={barWidth}
                    height={barHeight}
                    rx="1.5"
                    fill="var(--accent)"
                  >
                    <title>{`${pt.date}: ${pt.rainfallMm.toFixed(1)} mm`}</title>
                  </rect>
                  {showLabel && (
                    <text
                      x={x + barWidth / 2}
                      y={chartHeight - 10}
                      textAnchor="middle"
                      fill="var(--fg-muted)"
                      fontSize="9.5"
                      fontFamily="var(--font-geist-mono), monospace"
                    >
                      {pt.date.slice(5)}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>
        </div>
      )}
    </section>
  );
}

