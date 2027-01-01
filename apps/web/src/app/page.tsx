import React from "react";
import { ConsoleShell } from "@/components/ConsoleShell";
import { FunctionalPillars } from "@/components/FunctionalPillars";
import { ScopeSummary } from "@/components/ScopeSummary";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { OverviewHero } from "@/features/overview/components/OverviewHero";

export default function HomePage() {
  return (
    <ConsoleShell>
      {/* 01 / ASYMMETRIC OVERVIEW HERO */}
      <OverviewHero />

      {/* CORE FUNCTIONAL PILLARS & BRAND PALETTE */}
      <FunctionalPillars />

      {/* 02 / SYSTEM & DEPENDENCY TELEMETRY STRIP */}
      <SystemStatusPanel />

      {/* 03 & 04 / PILOT BOUNDARIES + EPISTEMIC PROVENANCE */}
      <ScopeSummary />
    </ConsoleShell>
  );
}
