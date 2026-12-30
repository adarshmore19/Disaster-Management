import { ConsoleShell } from "@/components/ConsoleShell";
import { OperationsOverviewView } from "@/features/operations/OperationsOverviewView";

export default function OperationsPage() {
  return (
    <ConsoleShell>
      <OperationsOverviewView />
    </ConsoleShell>
  );
}

