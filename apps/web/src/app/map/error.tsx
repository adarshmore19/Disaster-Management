"use client";

import React from "react";
import { ConsoleShell } from "@/components/ConsoleShell";
import { AlertTriangleIcon, RefreshIcon } from "@/components/Icons";

export default function MapError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <ConsoleShell>
      <div
        role="alert"
        className="rounded-[6px] border border-danger-border bg-danger-bg p-6 text-danger-fg"
      >
        <div className="flex items-start gap-3">
          <AlertTriangleIcon className="mt-0.5 h-5 w-5 shrink-0 text-danger-border" />
          <div className="space-y-3">
            <h2 className="font-display text-lg font-semibold">
              GIS Operations Workspace Unavailable
            </h2>
            <p className="text-xs leading-relaxed">
              {error.message || "Failed to initialize the Chandrapur spatial workspace."}
            </p>
            <button
              type="button"
              onClick={() => reset()}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-[4px] border border-danger-border bg-surface-raised px-3.5 py-2 text-xs font-semibold text-ink transition-colors hover:bg-surface-hover sm:min-h-[36px]"
            >
              <RefreshIcon className="h-3.5 w-3.5" />
              <span>Retry GIS Workspace</span>
            </button>
          </div>
        </div>
      </div>
    </ConsoleShell>
  );
}

