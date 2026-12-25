import React from "react";
import { ConsoleShell } from "@/components/ConsoleShell";
import { GeographyWorkspace } from "@/components/map/GeographyWorkspace";

export default function MapPage() {
  return (
    <ConsoleShell>
      <GeographyWorkspace />
    </ConsoleShell>
  );
}

