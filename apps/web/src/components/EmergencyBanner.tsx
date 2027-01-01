import React from "react";
import { AlertTriangleIcon } from "@/components/Icons";
import { BRAND_CONFIG } from "@/lib/brand";
import type { OperationalMode } from "@/types/api";

interface EmergencyBannerProps {
  operationalMode: OperationalMode;
  emergencyNumber?: string;
}

export function EmergencyBanner({
  operationalMode,
  emergencyNumber = BRAND_CONFIG.emergencyNumber,
}: EmergencyBannerProps) {
  return (
    <aside
      role="region"
      aria-label="Emergency and operational boundary notice"
      className="border-b border-warn-border/45 bg-warn-bg px-4 py-2 text-xs text-warn-fg sm:px-6"
    >
      <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <p className="flex flex-wrap items-center gap-2.5 font-medium">
          <AlertTriangleIcon className="h-3.5 w-3.5 shrink-0 text-warn-border" />
          <span className="inline-flex items-center rounded-full border border-warn-border/50 bg-surface-raised px-2 py-0.5 text-[11px] font-semibold tracking-wide text-warn-fg">
            {operationalMode === "simulation" ? "Unmonitored Prototype" : "Pilot Decision Support"}
          </span>
          <span>
            Not an official public warning or dispatch system. Direct real emergencies to{" "}
            <strong className="font-semibold underline decoration-warn-border/70 underline-offset-2">
              India Emergency {emergencyNumber}
            </strong>
            .
          </span>
        </p>
        <p className="text-xs text-warn-fg/85">
          Human officers retain all priority, evacuation, and route-safety decisions.
        </p>
      </div>
    </aside>
  );
}
