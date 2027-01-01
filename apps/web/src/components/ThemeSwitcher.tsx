"use client";

import React from "react";
import { motion } from "motion/react";
import { MonitorIcon, MoonIcon, SunIcon } from "@/components/Icons";
import { type ThemePreference, useTheme } from "@/components/ThemeProvider";
import { MOTION_SPRING_SNAPPY } from "@/lib/motion";

const OPTIONS: Array<{
  value: ThemePreference;
  label: string;
  Icon: React.ComponentType<{ className?: string }>;
}> = [
  { value: "system", label: "System", Icon: MonitorIcon },
  { value: "light", label: "Light", Icon: SunIcon },
  { value: "dark", label: "Dark", Icon: MoonIcon },
];

export function ThemeSwitcher({ namespace = "sidebar" }: { namespace?: string }) {
  const { preference, setPreference } = useTheme();

  return (
    <div
      role="group"
      aria-label="Color theme mode"
      className="inline-flex max-w-full items-center rounded-lg border border-line bg-surface-muted p-0.5"
    >
      {OPTIONS.map(({ value, label, Icon }) => {
        const active = preference === value;
        return (
          <button
            key={value}
            type="button"
            aria-pressed={active}
            onClick={() => setPreference(value)}
            className={`relative inline-flex min-h-[44px] items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors sm:min-h-[32px] sm:px-2.5 ${
              active ? "text-ink" : "text-ink-muted hover:text-ink"
            }`}
          >
            {active && (
              <motion.span
                layoutId={`theme-pill-${namespace}`}
                transition={MOTION_SPRING_SNAPPY}
                aria-hidden="true"
                className="absolute inset-0 rounded-md bg-surface-raised shadow-sm ring-1 ring-line-strong"
              />
            )}
            <Icon className="relative z-10 h-3.5 w-3.5" />
            <span className="relative z-10 sr-only sm:not-sr-only">{label}</span>
          </button>
        );
      })}
    </div>
  );
}
