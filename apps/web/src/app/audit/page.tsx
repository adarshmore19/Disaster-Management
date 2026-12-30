import { ConsoleShell } from "@/components/ConsoleShell";
import { AuditLedgerView } from "@/features/operations/AuditLedgerView";

export default function AuditPage() {
  return (
    <ConsoleShell>
      <AuditLedgerView />
    </ConsoleShell>
  );
}

