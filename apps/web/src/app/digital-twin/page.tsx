import { ConsoleShell } from "@/components/ConsoleShell";
import { DigitalTwinConsoleView } from "@/features/digital-twin/DigitalTwinConsoleView";

export default function DigitalTwinPage() {
  return (
    <ConsoleShell>
      <DigitalTwinConsoleView />
    </ConsoleShell>
  );
}

