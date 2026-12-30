import React from "react";
import { ConsoleShell } from "@/components/ConsoleShell";

export default function MapLoading() {
  return (
    <ConsoleShell>
      <div
        aria-busy="true"
        aria-label="Loading Chandrapur GIS Operations Map"
        className="space-y-6"
      >
        <div className="rounded-[6px] border border-line bg-surface p-4 sm:p-5">
          <div className="h-12 rounded-[4px] bg-surface-muted" />
          <div className="mt-4 grid grid-cols-1 gap-5 xl:grid-cols-12">
            <div className="h-[420px] rounded-[4px] bg-surface-muted sm:h-[540px] xl:col-span-8" />
            <div className="space-y-4 xl:col-span-4">
              <div className="h-64 rounded-[4px] bg-surface-muted" />
              <div className="h-56 rounded-[4px] bg-surface-muted" />
            </div>
          </div>
        </div>
      </div>
    </ConsoleShell>
  );
}

