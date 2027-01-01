"use client";

import React from "react";
import { MonitorIcon, MoonIcon, SunIcon } from "@/components/Icons";
import { type ThemePreference, useTheme } from "@/components/ThemeProvider";

const OPTIONS: Array<{
  value: ThemePreference;
  label: string;
  Icon: React.ComponentType<{ className?: string }>;
}> = [
  { value: "system", label: "System", Icon: MonitorIcon },
  { value: "light", label: "Light", Icon: SunIcon },
  { value: "dark", label: "Dark", Icon: MoonIcon },
];

export function ThemeSwitcher() {
  const { preference, setPreference } = useTheme();

  return (
    <div
      role="group"
      aria-label="Color theme mode"
      className="inline-flex max-w-full items-center rounded-[4px] border border-line bg-surface-muted p-0.5"
    >
      {OPTIONS.map(({ value, label, Icon }) => {
        const active = preference === value;
        return (
          <button
            key={value}
            type="button"
            aria-pressed={active}
            onClick={() => setPreference(value)}
            className={`inline-flex min-h-[44px] items-center gap-1 rounded-[3px] px-2 py-1 text-[11px] font-medium transition-colors active:scale-[0.985] sm:min-h-[34px] sm:px-2 ${
              active
                ? "bg-surface-raised text-ink shadow-sm ring-1 ring-line-strong"
                : "text-ink-muted hover:bg-surface-hover hover:text-ink"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            <span className="sr-only sm:not-sr-only">{label}</span>
          </button>
        );
      })}
    </div>
  );
}
