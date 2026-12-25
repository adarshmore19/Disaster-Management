import React from "react";
import { AlertTriangleIcon } from "@/components/Icons";

interface EmergencyBannerProps {
  operationalMode: "simulation" | "pilot";
  emergencyNumber?: string;
}

export function EmergencyBanner({
  operationalMode,
  emergencyNumber = "112",
}: EmergencyBannerProps) {
  return (
    <aside
      role="region"
      aria-label="Emergency and operational boundary notice"
      className="border-b border-[var(--warn-border)] bg-[var(--warn-bg)] px-4 py-2 text-xs text-[var(--warn-fg)]"
    >
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <p className="flex flex-wrap items-center gap-2 font-medium">
          <AlertTriangleIcon className="h-3.5 w-3.5 shrink-0 text-[var(--warn-border)]" />
          <span className="inline-flex items-center rounded-[3px] border border-[var(--warn-border)] bg-surface-raised px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[var(--warn-fg)]">
            {operationalMode === "simulation" ? "Unmonitored Prototype" : "Pilot Decision Support"}
          </span>
          <span>
            Not an official public warning or dispatch system. Direct real emergencies to{" "}
            <strong className="font-bold underline decoration-[var(--warn-border)] underline-offset-2">
              India Emergency {emergencyNumber}
            </strong>
            .
          </span>
        </p>
        <p className="text-[11px] opacity-90">
          Human officers retain all priority, evacuation, and route-safety decisions.
        </p>
      </div>
    </aside>
  );
}
