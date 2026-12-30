"use client";

import React, { useState } from "react";
import { motion } from "motion/react";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";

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
    <div className="relative overflow-hidden rounded-[6px] border border-hero-line bg-black/20 p-4 text-hero-fg">
      <div className="flex items-center justify-between gap-2 border-b border-hero-line pb-2">
        <span className="font-mono text-[11px] uppercase tracking-wider text-hero-muted">
          HydroRIVERS DAG Topology · Static Reference Benchmarks
        </span>
        <span className="rounded-[2px] border border-hero-line bg-black/25 px-1.5 py-0.5 font-mono text-[10px] text-hero-fg">
          6,160 SEGMENTS
        </span>
      </div>

      <svg
        viewBox="0 0 420 210"
        role="img"
        aria-label="Schematic of Wardha via Bamni and Wainganga via Pauni joining at the Pranhita confluence"
        className="mt-2 w-full"
      >
        {/* Subtle topographic contour elevation arcs */}
        <g fill="none" stroke="currentColor" strokeOpacity="0.1" strokeWidth="1">
          <path d="M 12 45 C 85 18, 165 62, 238 30 C 310 -2, 365 40, 412 18" />
          <path d="M 6 95 C 95 72, 162 114, 240 86 C 325 58, 368 96, 416 74" />
          <path d="M 18 152 C 110 130, 175 166, 250 144 C 318 124, 368 155, 410 138" />
        </g>

        {/* Unnamed / unclassified dashed tributary */}
        <motion.path
          d="M 148 22 C 142 54, 148 76, 164 96"
          fill="none"
          stroke="var(--neutral-border)"
          strokeOpacity="0.8"
          strokeWidth="1.6"
          strokeDasharray="4 4"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: "easeOut", delay: 0.12 }}
        />

        {/* Wardha mainstem */}
        <motion.path
          d="M 48 36 C 76 64, 92 84, 134 106 C 168 124, 194 128, 224 134"
          fill="none"
          stroke="#60A5FA"
          strokeWidth={selected === "wardha" ? 4.2 : 3}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO }}
        />

        {/* Wainganga mainstem */}
        <motion.path
          d="M 358 30 C 334 56, 314 78, 286 102 C 266 120, 246 128, 224 134"
          fill="none"
          stroke="#2DD4BF"
          strokeWidth={selected === "wainganga" ? 4.2 : 3}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.data, ease: MOTION_EASE_OUT_EXPO, delay: 0.08 }}
        />

        {/* Pranhita downstream */}
        <motion.path
          d="M 224 134 C 226 154, 236 172, 242 194"
          fill="none"
          stroke="#818CF8"
          strokeWidth={selected === "confluence" ? 4.8 : 3.6}
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: 1 }}
          transition={{ duration: MOTION_DURATION.base, ease: "easeOut", delay: 0.18 }}
        />

        {/* Labels */}
        <text x="16" y="24" fill="var(--hero-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          WARDHA (2,510)
        </text>
        <text x="278" y="20" fill="var(--hero-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          WAINGANGA (3,144)
        </text>
        <text x="122" y="16" fill="var(--hero-muted)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          Tributaries (NULL)
        </text>
        <text x="252" y="190" fill="var(--hero-fg)" fontSize="10" fontFamily="var(--font-geist-mono), monospace">
          PRANHITA (399)
        </text>

        {/* Interactive Node: Bamni */}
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
          <circle
            cx="106"
            cy="90"
            r={selected === "wardha" ? 13 : 10}
            fill="transparent"
            stroke="var(--focus)"
            strokeWidth="1.5"
            className="opacity-0 group-focus-visible:opacity-100"
          />
          <circle
            cx="106"
            cy="90"
            r={selected === "wardha" ? 9 : 6.5}
            fill="var(--hero-bg)"
            stroke="#60A5FA"
            strokeWidth="2.2"
          />
          <text x="18" y="114" fill="var(--hero-fg)" fontSize="10.5" fontWeight="600">
            Bamni (HFL 176.45m)
          </text>
        </g>

        {/* Interactive Node: Pauni */}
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
          <circle
            cx="306"
            cy="84"
            r={selected === "wainganga" ? 13 : 10}
            fill="transparent"
            stroke="var(--focus)"
            strokeWidth="1.5"
            className="opacity-0 group-focus-visible:opacity-100"
          />
          <circle
            cx="306"
            cy="84"
            r={selected === "wainganga" ? 9 : 6.5}
            fill="var(--hero-bg)"
            stroke="#2DD4BF"
            strokeWidth="2.2"
          />
          <text x="276" y="108" fill="var(--hero-fg)" fontSize="10.5" fontWeight="600">
            Pauni (HFL 237.12m)
          </text>
        </g>

        {/* Interactive Node: Confluence */}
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
          <circle
            cx="224"
            cy="134"
            r={selected === "confluence" ? 13.5 : 11}
            fill="transparent"
            stroke="var(--focus)"
            strokeWidth="1.5"
            className="opacity-0 group-focus-visible:opacity-100"
          />
          <circle
            cx="224"
            cy="134"
            r={selected === "confluence" ? 9.5 : 7}
            fill="var(--hero-bg)"
            stroke="var(--warn-border)"
            strokeWidth="2.2"
          />
          <text
            x="80"
            y="158"
            fill="var(--hero-fg)"
            fontSize="10"
            fontFamily="var(--font-geist-mono), monospace"
          >
            Confluence #41201057
          </text>
        </g>
      </svg>

      {/* Node Selector Buttons & Dynamic Provenance Details */}
      <div className="mt-2 flex flex-wrap gap-1.5">
        {(["wardha", "wainganga", "confluence"] as const).map((id) => {
          const isSelected = selected === id;
          return (
            <button
              key={id}
              type="button"
              aria-pressed={isSelected}
              onClick={() => setSelected(id)}
              className={`min-h-[36px] rounded-[4px] border px-2.5 py-1 font-mono text-[11px] uppercase tracking-wide transition-colors active:scale-[0.985] ${
                isSelected
                  ? "border-accent bg-accent font-semibold text-accent-fg"
                  : "border-hero-line bg-black/20 text-hero-muted hover:text-hero-fg"
              }`}
            >
              {id === "wardha"
                ? "Bamni · Wardha"
                : id === "wainganga"
                  ? "Pauni · Wainganga"
                  : "Confluence · Pranhita"}
            </button>
          );
        })}
      </div>

      <div className="mt-2.5 border-t border-hero-line pt-2 text-xs">
        <p className="font-semibold text-hero-fg">{active.title}</p>
        <p className="mt-0.5 font-mono text-[11px] tabular-nums text-hero-fg/90">
          {active.metrics}
        </p>
        <p className="mt-1 text-[11px] leading-relaxed text-hero-muted">{active.note}</p>
      </div>
    </div>
  );
}
