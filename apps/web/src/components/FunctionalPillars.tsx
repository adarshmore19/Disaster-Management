"use client";

import React from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import {
  ActivityIcon,
  AlertTriangleIcon,
  ChevronRightIcon,
  CompassIcon,
  CrosshairIcon,
} from "@/components/Icons";
import { ScrollRevealSection } from "@/components/MotionPrimitives";
import { BRAND_CONFIG, type BrandPillar } from "@/lib/brand";
import { MOTION_DURATION, MOTION_EASE_OUT_EXPO } from "@/lib/motion";

const PILLAR_ICONS: Record<BrandPillar["key"], React.ComponentType<{ className?: string }>> = {
  predict: ActivityIcon,
  visualize: CompassIcon,
  coordinate: AlertTriangleIcon,
  respond: CrosshairIcon,
};

const PILLAR_META: Record<
  BrandPillar["key"],
  {
    status: string;
    badgeClass: string;
  }
> = {
  predict: {
    status: "Phase B · Label-gated",
    badgeClass: "bg-[#FF5722]/12 text-[#FF5722] border-[#FF5722]/30",
  },
  visualize: {
    status: "Phase C · 12 Evidence Layers",
    badgeClass: "bg-[#00B4D8]/12 text-[#0284C7] dark:text-[#38BDF8] border-[#00B4D8]/30",
  },
  coordinate: {
    status: "Phase D · Human-verified RBAC",
    badgeClass: "bg-surface-muted text-ink border-line-strong",
  },
  respond: {
    status: "Phase D · Officer dispatch",
    badgeClass: "bg-[#FFA000]/15 text-[#B45309] dark:text-[#FBBF24] border-[#FFA000]/35",
  },
};

export function FunctionalPillars() {
  const prefersReducedMotion = useReducedMotion();
  const intelligencePillars = BRAND_CONFIG.pillars.slice(0, 2);
  const operationsPillars = BRAND_CONFIG.pillars.slice(2, 4);

  return (
    <ScrollRevealSection
      aria-labelledby="core-pillars-heading"
      className="border-t border-line pt-10 sm:pt-12"
    >
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:gap-12">
        {/* Left editorial intro column */}
        <div className="space-y-4 lg:col-span-4">
          <div>
            <p className="text-xs font-medium text-ink-muted">Platform Architecture</p>
            <h2
              id="core-pillars-heading"
              className="font-display mt-1.5 text-2xl font-semibold tracking-[-0.03em] text-ink"
            >
              Core Functional Pillars
            </h2>
          </div>

          <p className="max-w-[42ch] text-sm leading-relaxed text-ink-muted">
            {BRAND_CONFIG.tagline}. Every capability progresses from verified telemetry and spatial
            relief modeling toward strictly human-approved operational dispatch.
          </p>

          <div
            className="flex items-center gap-2 pt-2"
            aria-label="SentinelAI brand color palette"
          >
            {[
              { label: "Navy", hex: BRAND_CONFIG.colors.navy },
              { label: "White", hex: BRAND_CONFIG.colors.white },
              { label: "Predict Orange", hex: BRAND_CONFIG.colors.orange },
              { label: "Respond Amber", hex: BRAND_CONFIG.colors.amber },
              { label: "Visualize Cyan", hex: BRAND_CONFIG.colors.cyan },
            ].map((swatch) => (
              <span
                key={swatch.hex}
                title={`${swatch.label} (${swatch.hex})`}
                className="inline-block h-2.5 w-6 rounded-full border border-line-strong"
                style={{ backgroundColor: swatch.hex }}
              />
            ))}
          </div>
        </div>

        {/* Right asymmetric 8-column functional composition */}
        <div className="space-y-6 lg:col-span-8">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {intelligencePillars.map((pillar, index) => {
              const Icon = PILLAR_ICONS[pillar.key];
              const meta = PILLAR_META[pillar.key];
              return (
                <motion.div
                  key={pillar.key}
                  initial={prefersReducedMotion ? false : { opacity: 0, y: 16 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.1 }}
                  transition={{
                    duration: MOTION_DURATION.base,
                    delay: index * 0.08,
                    ease: MOTION_EASE_OUT_EXPO,
                  }}
                >
                  <Link
                    href={pillar.href}
                    className="group flex h-full flex-col justify-between gap-6 rounded-2xl border border-line bg-surface p-6 transition-colors duration-150 hover:border-line-strong hover:bg-surface-hover/50 active:scale-[0.99]"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <span
                        className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-[11px] font-bold tracking-[0.08em] ${meta.badgeClass}`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        <span>{pillar.label}</span>
                      </span>
                      <span className="text-xs text-ink-muted">{meta.status}</span>
                    </div>

                    <div className="flex items-end justify-between gap-4">
                      <p className="text-sm leading-relaxed text-ink-muted group-hover:text-ink">
                        {pillar.description}
                      </p>
                      <ChevronRightIcon className="h-4 w-4 shrink-0 text-ink-muted transition-transform duration-150 group-hover:translate-x-1 group-hover:text-ink" />
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </div>

          <div className="grid grid-cols-1 gap-6 border-t border-line pt-6 sm:grid-cols-2">
            {operationsPillars.map((pillar, index) => {
              const Icon = PILLAR_ICONS[pillar.key];
              const meta = PILLAR_META[pillar.key];
              return (
                <motion.div
                  key={pillar.key}
                  initial={prefersReducedMotion ? false : { opacity: 0, y: 16 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.1 }}
                  transition={{
                    duration: MOTION_DURATION.base,
                    delay: 0.16 + index * 0.08,
                    ease: MOTION_EASE_OUT_EXPO,
                  }}
                >
                  <Link
                    href={pillar.href}
                    className="group -mx-3 flex flex-col gap-2.5 rounded-xl px-3 py-3 transition-colors duration-150 hover:bg-surface-hover/55 active:scale-[0.99]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-bold tracking-[0.08em] ${meta.badgeClass}`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                          <span>{pillar.label}</span>
                        </span>
                        <span className="text-xs text-ink-muted">{meta.status}</span>
                      </div>
                      <ChevronRightIcon className="h-4 w-4 text-ink-muted transition-transform duration-150 group-hover:translate-x-1 group-hover:text-ink" />
                    </div>
                    <p className="text-sm leading-relaxed text-ink-muted group-hover:text-ink">
                      {pillar.description}
                    </p>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </div>
      </div>
    </ScrollRevealSection>
  );
}
