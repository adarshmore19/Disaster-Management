import { ConsoleShell } from "@/components/ConsoleShell";
import { IncidentDetailView } from "@/features/operations/IncidentDetailView";

export default async function IncidentDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return (
    <ConsoleShell>
      <IncidentDetailView incidentId={id} />
    </ConsoleShell>
  );
}

