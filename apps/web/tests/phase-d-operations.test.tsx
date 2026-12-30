import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { OpsSessionProvider } from "@/components/OpsSessionProvider";
import { IncidentsWorkspaceView } from "@/features/operations/IncidentsWorkspaceView";
import { OperationsOverviewView } from "@/features/operations/OperationsOverviewView";

function mockAuthActor(role: string, permissions: string[], authenticated = true) {
  return {
    actor_id: `user-${role}`,
    username: role,
    role,
    authenticated,
    permissions,
    csrf_token: "test-csrf",
  };
}

describe("Phase D Emergency Operations UI & RBAC", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it("renders real operational KPIs and recent audit entries", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify(
              mockAuthActor("readonly_reviewer", ["incidents:read", "operations:read", "audit:read"])
            ),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/operations/overview")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              generated_at: "2026-12-30T10:00:00+00:00",
              data_freshness_note: "Live Chandrapur PostGIS database query (no fabricated fixtures).",
              incidents: { total: 4, active: 2, unverified: 1, critical: 1, resolved: 1 },
              shelters: { verified: 3, operational: 2, capacity: 250, occupancy: 45, remaining_capacity: 205 },
              resources: { total: 7, available: 5, deployed: 2, unavailable: 0, pending_assignments: 1 },
              road_closures: { verified_closed: 1, unverified: 1 },
              recent_incidents: [
                {
                  id: "inc-rec-1",
                  title: "Wardha Ghat Rise",
                  description: "Observed seepage",
                  category: "flooding",
                  hazard_type: "flood",
                  severity: "high",
                  status: "verified",
                  verification_status: "verified",
                  locality_id: null,
                  locality_name: null,
                  geometry: null,
                  source: "operator_entry",
                  reporter_name: null,
                  reporter_contact: null,
                  evidence_references: [],
                  assigned_officer_id: null,
                  assigned_officer_name: null,
                  rejection_reason: null,
                  version: 1,
                  created_by: "ddma_officer",
                  created_at: "2026-12-30T09:50:00+00:00",
                  updated_at: "2026-12-30T09:55:00+00:00",
                },
              ],
              recent_assignments: [],
              recent_closures: [],
              recent_audit: [
                {
                  id: "aud-1",
                  actor_id: "ddma_officer",
                  actor_role: "ddma_officer",
                  action: "incident.verify",
                  entity_type: "incident",
                  entity_id: "inc-rec-1",
                  previous_state: null,
                  new_state: null,
                  reason: "Field team confirmed water level",
                  request_id: "req-1",
                  metadata: {},
                  created_at: "2026-12-30T09:58:00+00:00",
                },
              ],
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <OperationsOverviewView />
      </OpsSessionProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Live Operational Command Overview")).toBeInTheDocument();
    });
    expect(screen.getByText("Wardha Ghat Rise")).toBeInTheDocument();
    expect(screen.getByText(/incident\.verify/)).toBeInTheDocument();
    expect(screen.getByText(/Remaining Cap:\s*205/)).toBeInTheDocument();
  });

  it("enforces role-based Incident Queue actions and submits valid incident creation for ddma_officer", async () => {
    const fetchSpy = vi.spyOn(global, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify(
              mockAuthActor("ddma_officer", ["incidents:read", "incidents:create", "incidents:verify"])
            ),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/incidents") && (!init || !init.method || init.method === "GET")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "inc-unv-1",
                  title: "Wardha Bund Overtopping",
                  description: "Embankment seepage near Ballarpur",
                  category: "flooding",
                  hazard_type: "flood",
                  severity: "critical",
                  status: "reported",
                  verification_status: "unverified",
                  locality_id: null,
                  locality_name: "Ballarpur",
                  geometry: null,
                  source: "control_room",
                  reporter_name: "Patrol-4",
                  reporter_contact: null,
                  evidence_references: [],
                  assigned_officer_id: null,
                  assigned_officer_name: null,
                  rejection_reason: null,
                  version: 1,
                  created_by: "ddma_officer",
                  created_at: "2026-12-30T09:00:00+00:00",
                  updated_at: "2026-12-30T09:00:00+00:00",
                },
              ],
              pagination: { total: 1, limit: 100, offset: 0 },
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/incidents") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "inc-new-2",
              title: "Erai Nala Culvert Overflow",
              description: "Road approach flooded",
              category: "flooding",
              hazard_type: "flood",
              severity: "high",
              status: "reported",
              verification_status: "unverified",
              locality_id: null,
              locality_name: null,
              geometry: null,
              source: "operator_entry",
              reporter_name: null,
              reporter_contact: null,
              evidence_references: [],
              assigned_officer_id: null,
              assigned_officer_name: null,
              rejection_reason: null,
              version: 1,
              created_by: "ddma_officer",
              created_at: "2026-12-30T10:05:00+00:00",
              updated_at: "2026-12-30T10:05:00+00:00",
            }),
            { status: 201 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <IncidentsWorkspaceView />
      </OpsSessionProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Wardha Bund Overtopping")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Verify" })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /\+ Report Incident/i }));
    fireEvent.change(screen.getByLabelText("Title"), {
      target: { value: "Erai Nala Culvert Overflow" },
    });
    fireEvent.change(screen.getByLabelText("Description"), {
      target: { value: "Road approach flooded" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit Incident Report" }));

    await waitFor(() => {
      const postCall = fetchSpy.mock.calls.find(
        ([u, init]) => String(u).includes("/api/v1/incidents") && init?.method === "POST"
      );
      expect(postCall).toBeDefined();
    });
  });

  it("hides incident creation and verification buttons for readonly_reviewer", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockAuthActor("readonly_reviewer", ["incidents:read"])), {
            status: 200,
          })
        );
      }
      if (url.includes("/api/v1/incidents")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "inc-ro-1",
                  title: "Review-Only Incident",
                  description: null,
                  category: "flooding",
                  hazard_type: "flood",
                  severity: "moderate",
                  status: "reported",
                  verification_status: "unverified",
                  locality_id: null,
                  locality_name: null,
                  geometry: null,
                  source: "operator_entry",
                  reporter_name: null,
                  reporter_contact: null,
                  evidence_references: [],
                  assigned_officer_id: null,
                  assigned_officer_name: null,
                  rejection_reason: null,
                  version: 1,
                  created_by: "ddma_officer",
                  created_at: "2026-12-30T09:00:00+00:00",
                  updated_at: "2026-12-30T09:00:00+00:00",
                },
              ],
              pagination: { total: 1, limit: 100, offset: 0 },
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <IncidentsWorkspaceView />
      </OpsSessionProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Review-Only Incident")).toBeInTheDocument();
    });
    expect(screen.queryByRole("button", { name: /\+ Report Incident/i })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Verify" })).not.toBeInTheDocument();
  });
});
