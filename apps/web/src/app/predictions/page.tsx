import { ConsoleShell } from "@/components/ConsoleShell";
import { PredictionConsoleView } from "@/features/predictions/PredictionConsoleView";

export default function PredictionsPage() {
  return (
    <ConsoleShell>
      <PredictionConsoleView />
    </ConsoleShell>
  );
}

