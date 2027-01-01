"use client";

import React, { useState } from "react";
import { motion } from "motion/react";
import {
  MOTION_DURATION,
  MOTION_EASE_OUT_EXPO,
  MOTION_SPRING_SNAPPY,
} from "@/lib/motion";

interface BasinNodeDetail {
  id: "wardha" | "wainganga" | "confluence";
  title: string;
  subtitle: string;
  metrics: string;
  note: string;
}

const BASIN_NODES: Record<BasinNodeDetail["id"], BasinNodeDetail> = {
  wardha: {
    id: "wardha",
    title: "Bamni (Balharsha) · Wardha River",
    subtitle: "INDOFLOODS-gauge-609 · Inside Chandrapur (19.81°N, 79.38°E)",
    metrics: "WL 171.50 m · DL 174.00 m · HFL 176.45 m · Basin 46,317 km²",
    note: "2,510 Wardha HydroRIVERS segments (36 local mainstem + 2,474 tributaries). Ghugus gauge location remains NULL.",
  },
  wainganga: {
    id: "wainganga",
    title: "Pauni · Wainganga River",
    subtitle: "INDOFLOODS-gauge-571 · Upstream Bhandara (20.7947°N, 79.6478°E)",
    metrics: "WL 226.73 m · DL 227.73 m · HFL 237.12 m · Basin 35,952 km²",
    note: "3,144 Wainganga segments (187 mainstem + 2,957 tributaries). Ashti border location remains NULL.",
  },
  confluence: {
    id: "confluence",
    title: "Wardha–Wainganga Confluence -> Pranhita",
    subtitle: "HydroRIVERS HYRIV_ID 41201057 · Verified DAG Topology",
    metrics: "Combined Catch. 99,615 km² · 399 Pranhita segments · 107 Unclassified",
    note: "Disconnected tributaries and unnamed streams (including Erai) retain NULL river names until official WRIS/CWC naming.",
  },
};

export function BasinConfluenceGraphic() {
  const [selected, setSelected] = useState<BasinNodeDetail["id"]>("confluence");
  const active = BASIN_NODES[selected];

  return (
    <div className="relative overflow-hidden rounded-2xl border border-line bg-surface p-5 shadow-sm sm:p-6">
      <div className="flex items-center justify-between gap-3 border-b border-line pb-3">
        <span className="text-xs font-medium text-ink-muted">
          HydroRIVERS DAG Topology · Static Benchmarks
        </span>
        <span className="rounded-full border border-line bg-surface-muted px-2.5 py-0.5 font-mono text-[11px] tabular-nums text-ink-muted">
          6,160 segments
        </span>
      </div>

      <svg
        viewBox="0 0 420 205"
        role="img"
        aria-label="Schematic of Wardha via Bamni and Wainganga via Pauni joining at the Pranhita confluence"
        className="mt-3 w-full text-ink"
      >
        <g fill="none" stroke="currentColor" strokeOpacity="0.06" strokeWidth="1">
          <path d="M 12 45 C 85 18, 165 62, 238 30 C 310 -2, 365 40, 412 18" />
          <path d="M 6 95 C 95 72, 162 114, 240 86 C 325 58, 368 96, 416 74" />
          <path d="M 18 152 C 110 130, 175 166, 250 144 C 318 124, 368 155, 410 138" />
        </g>

        <motion.path
          d="M 148 22 C 142 54, 148 76, 164 96"
          fill="none"
          stroke="var(--neutral-border)"
          strokeOpacity="0.7"
          strokeWidth="1.6"
          strokeDasharray="4 4"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: "easeOut", delay: 0.14 }}
        />

        <motion.path
          d="M 48 36 C 76 64, 92 84, 134 106 C 168 124, 194 128, 224 134"
          fill="none"
          stroke="#3B82F6"
          strokeWidth={selected === "wardha" ? 4.2 : 2.8}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO }}
        />

        <motion.path
          d="M 358 30 C 334 56, 314 78, 286 102 C 266 120, 246 128, 224 134"
          fill="none"
          stroke="#0D9488"
          strokeWidth={selected === "wainganga" ? 4.2 : 2.8}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO, delay: 0.1 }}
        />

        <motion.path
          d="M 224 134 C 226 154, 236 172, 242 190"
          fill="none"
          stroke="#6366F1"
          strokeWidth={selected === "confluence" ? 4.6 : 3.2}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.base, ease: "easeOut", delay: 0.2 }}
        />

        <text x="16" y="24" fill="var(--fg-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          WARDHA (2,510)
        </text>
        <text x="278" y="20" fill="var(--fg-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          WAINGANGA (3,144)
        </text>
        <text x="122" y="16" fill="var(--fg-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          Tributaries (NULL)
        </text>
        <text x="252" y="186" fill="var(--fg)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          PRANHITA (399)
        </text>

        <g
          role="button"
          tabIndex={0}
          aria-pressed={selected === "wardha"}
          aria-label="Inspect Wardha Bamni gauge benchmark"
          onClick={() => setSelected("wardha")}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              setSelected("wardha");
            }
          }}
          className="group cursor-pointer rounded focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus)]"
        >
          {selected === "wardha" && (
            <motion.circle
              cx="106"
              cy="90"
              r={15}
              fill="#3B82F6"
              fillOpacity={0.14}
              initial={{ scale: 0.7, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={MOTION_SPRING_SNAPPY}
            />
          )}
          <circle
            cx="106"
            cy="90"
            r={selected === "wardha" ? 8.5 : 6}
            fill="var(--surface)"
            stroke="#3B82F6"
            strokeWidth="2.4"
          />
          <text x="18" y="114" fill="var(--fg)" fontSize="10.5" fontWeight="600">
            Bamni (HFL 176.45m)
          </text>
        </g>

        <g
          role="button"
          tabIndex={0}
          aria-pressed={selected === "wainganga"}
          aria-label="Inspect Wainganga Pauni gauge benchmark"
          onClick={() => setSelected("wainganga")}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              setSelected("wainganga");
            }
          }}
          className="group cursor-pointer rounded focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus)]"
        >
          {selected === "wainganga" && (
            <motion.circle
              cx="306"
              cy="84"
              r={15}
              fill="#0D9488"
              fillOpacity={0.14}
              initial={{ scale: 0.7, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={MOTION_SPRING_SNAPPY}
            />
          )}
          <circle
            cx="306"
            cy="84"
            r={selected === "wainganga" ? 8.5 : 6}
            fill="var(--surface)"
            stroke="#0D9488"
            strokeWidth="2.4"
          />
          <text x="276" y="108" fill="var(--fg)" fontSize="10.5" fontWeight="600">
            Pauni (HFL 237.12m)
          </text>
        </g>

        <g
          role="button"
          tabIndex={0}
          aria-pressed={selected === "confluence"}
          aria-label="Inspect Wardha-Wainganga Confluence"
          onClick={() => setSelected("confluence")}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              setSelected("confluence");
            }
          }}
          className="group cursor-pointer rounded focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--focus)]"
        >
          {selected === "confluence" && (
            <motion.circle
              cx="224"
              cy="134"
              r={16}
              fill="#6366F1"
              fillOpacity={0.15}
              initial={{ scale: 0.7, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={MOTION_SPRING_SNAPPY}
            />
          )}
          <circle
            cx="224"
            cy="134"
            r={selected === "confluence" ? 9 : 6.5}
            fill="var(--surface)"
            stroke="var(--warn-border)"
            strokeWidth="2.4"
          />
          <text
            x="78"
            y="158"
            fill="var(--fg-muted)"
            fontSize="10"
            fontFamily="var(--font-geist-mono), monospace"
          >
            Confluence #41201057
          </text>
        </g>
      </svg>

      <div className="mt-3 inline-flex max-w-full flex-wrap gap-1 rounded-lg border border-line bg-surface-muted p-1">
        {(["wardha", "wainganga", "confluence"] as const).map((id) => {
          const isSelected = selected === id;
          return (
            <button
              key={id}
              type="button"
              aria-pressed={isSelected}
              onClick={() => setSelected(id)}
              className={`relative min-h-[34px] rounded-md px-3 py-1 text-xs font-medium transition-colors ${
                isSelected ? "text-ink" : "text-ink-muted hover:text-ink"
              }`}
            >
              {isSelected && (
                <motion.span
                  layoutId="basin-node-pill"
                  transition={MOTION_SPRING_SNAPPY}
                  aria-hidden="true"
                  className="absolute inset-0 rounded-md bg-surface-raised shadow-sm ring-1 ring-line-strong"
                />
              )}
              <span className="relative z-10">
                {id === "wardha"
                  ? "Bamni · Wardha"
                  : id === "wainganga"
                    ? "Pauni · Wainganga"
                    : "Confluence · Pranhita"}
              </span>
            </button>
          );
        })}
      </div>

      <motion.div
        key={active.id}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22, ease: MOTION_EASE_OUT_EXPO }}
        className="mt-3.5 border-t border-line pt-3 text-xs"
      >
        <p className="font-semibold text-ink">{active.title}</p>
        <p className="mt-1 font-mono text-[11px] tabular-nums text-ink">{active.metrics}</p>
        <p className="mt-1.5 text-xs leading-relaxed text-ink-muted">{active.note}</p>
      </motion.div>
    </div>
  );
}
