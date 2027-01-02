import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ConsoleShell } from "@/components/ConsoleShell";
import { OpsSessionProvider } from "@/components/OpsSessionProvider";
import { DataImportsView } from "@/features/operations/DataImportsView";
import { IncidentsWorkspaceView } from "@/features/operations/IncidentsWorkspaceView";
import { OperationsOverviewView } from "@/features/operations/OperationsOverviewView";
import { RoadClosuresView } from "@/features/operations/RoadClosuresView";
import { OperatorAuthPanel } from "@/features/operations/ops-ui";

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
      expect(screen.getByText("India Operational Command Overview")).toBeInTheDocument();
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

  it("renders CSV/GeoJSON DataImportsView, validation errors, and officer approval workflow", async () => {
    const fetchSpy = vi.spyOn(global, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify(
              mockAuthActor("ddma_officer", ["operations:view", "resources:manage", "incidents:verify"])
            ),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/operations/imports/batch-1/approve") && init?.method === "POST") {
        return Promise.resolve(new Response(JSON.stringify({ id: "batch-1", status: "published" }), { status: 200 }));
      }
      if (url.includes("/api/v1/operations/imports")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "batch-1",
                  category: "shelters",
                  source_format: "csv",
                  filename: "chandrapur_shelters.csv",
                  file_checksum_sha256: "abc123def456",
                  source_organization: "Chandrapur DDMA",
                  last_verified_at: null,
                  input_crs: "EPSG:4326",
                  is_test_data: false,
                  status: "previewed",
                  total_rows: 2,
                  valid_rows: 1,
                  invalid_rows: 1,
                  duplicate_rows: 0,
                  validation_errors: [
                    { row_number: 2, field: "coordinates", message: "WGS84 outside Chandrapur bounds" },
                  ],
                  duplicate_details: [],
                  preview_sample: [],
                  uploaded_by: "user:ddma_officer",
                  approved_by: null,
                  approval_note: null,
                  created_at: "2026-12-30T10:00:00+00:00",
                  published_at: null,
                },
              ],
              pagination: { total: 1, limit: 50, offset: 0 },
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/operations/contacts")) {
        return Promise.resolve(
          new Response(JSON.stringify({ items: [], pagination: { total: 0, limit: 50, offset: 0 } }), {
            status: 200,
          })
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <DataImportsView />
      </OpsSessionProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("chandrapur_shelters.csv")).toBeInTheDocument();
    });
    expect(screen.getByText(/WGS84 outside Chandrapur bounds/)).toBeInTheDocument();
    expect(screen.getByText(/No official Chandrapur control-room contacts published yet/i)).toBeInTheDocument();

    const approveBtn = await screen.findByRole("button", { name: /Approve & Publish 1 Valid Row/i });
    fireEvent.click(approveBtn);

    await waitFor(() => {
      const call = fetchSpy.mock.calls.find(([u]) =>
        String(u).includes("/api/v1/operations/imports/batch-1/approve")
      );
      expect(call).toBeDefined();
    });
  });

  it("renders all 12 domain navigation links in ConsoleShell and supports sidebar collapse", () => {
    render(
      <ConsoleShell>
        <div>Workspace Content</div>
      </ConsoleShell>
    );
    for (const label of [
      "Overview",
      "GIS Map",
      "Digital Twin",
      "Predictions",
      "Command Center",
      "Incidents",
      "Shelters",
      "Resources",
      "Assignments",
      "Road Closures",
      "Data Imports",
      "Audit Logs",
    ]) {
      expect(screen.getByRole("link", { name: label })).toBeInTheDocument();
    }
    fireEvent.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeInTheDocument();
  });

  it("surfaces error alerts instead of silently swallowing RoadClosuresView verification failures", async () => {
    vi.spyOn(global, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(JSON.stringify(mockAuthActor("ddma_officer", ["closures:report", "closures:verify"])), {
            status: 200,
          })
        );
      }
      if (url.includes("/api/v1/road-closures") && (!init || !init.method || init.method === "GET")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  id: "rc-1",
                  road_identifier: "SH-264 Bridge",
                  reason: "Waterlogging test",
                  status: "reported",
                  verification_status: "unverified",
                  locality_id: null,
                  locality_name: null,
                  geometry: null,
                  evidence_references: [],
                  start_time: "2026-12-30T08:00:00+00:00",
                  expected_review_at: null,
                  reopened_at: null,
                  reported_by: "ddma_officer",
                  verified_by: null,
                  version: 1,
                  created_at: "2026-12-30T08:00:00+00:00",
                  updated_at: "2026-12-30T08:00:00+00:00",
                },
              ],
              pagination: { total: 1, limit: 100, offset: 0 },
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/verify") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({ error: { code: "http_409", message: "Stale road closure version" } }),
            { status: 409 }
          )
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <RoadClosuresView />
      </OpsSessionProvider>
    );

    const verifyBtn = await screen.findByRole("button", { name: "Verify Closed" });
    fireEvent.click(verifyBtn);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Stale road closure version");
    });
  });

  it("allows cookie-session users to rotate passwords via OperatorAuthPanel", async () => {
    const fetchSpy = vi.spyOn(global, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              ...mockAuthActor("ddma_officer", ["operations:view"]),
              auth_method: "cookie_session",
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/auth/change-password") && init?.method === "POST") {
        return Promise.resolve(
          new Response(JSON.stringify({ status: "ok", revoked_other_sessions: "1" }), { status: 200 })
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <OperatorAuthPanel />
      </OpsSessionProvider>
    );

    const rotateBtn = await screen.findByRole("button", { name: "Rotate Password" });
    fireEvent.click(rotateBtn);
    fireEvent.change(screen.getByLabelText("Current password"), { target: { value: "CurrentPass!2026" } });
    fireEvent.change(screen.getByLabelText("New password"), { target: { value: "NewStrongPass!2026" } });
    fireEvent.change(screen.getByLabelText("Confirm new password"), { target: { value: "NewStrongPass!2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Password" }));

    await waitFor(() => {
      expect(screen.getByRole("status")).toHaveTextContent(/revoked: 1/i);
    });
    expect(
      fetchSpy.mock.calls.some(([u]) => String(u).includes("/api/v1/auth/change-password"))
    ).toBe(true);
  });

  it("renders OperationsOverviewView and IncidentsWorkspaceView in public read-only mode without auth wall", async () => {
    const fetchSpy = vi.spyOn(global, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/v1/auth/session") || url.includes("/api/v1/auth/me")) {
        return Promise.resolve(new Response(JSON.stringify({ detail: "Not signed in" }), { status: 401 }));
      }
      if (url.includes("/api/v1/operations/overview")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              generated_at: "2027-01-02T12:00:00Z",
              data_freshness_note: "Public read-only snapshot.",
              access_mode: "public_readonly",
              geographic_scope: {
                country: "India",
                active_region: "All India",
                village_coverage_note: "36 States/UTs + Chandrapur 1,886 pilot villages.",
              },
              national_context: {
                states_and_uts: 36,
                districts_mapped: 736,
                historical_events_count: 2119,
                chandrapur_pilot_villages: 1886,
              },
              incidents: { total: 1, active: 0, unverified: 1, critical: 0, resolved: 0 },
              shelters: { verified: 1, operational: 1, capacity: 100, occupancy: 10, remaining_capacity: 90 },
              resources: { available: 2, deployed: 0, unavailable: 0, pending_assignments: 0 },
              road_closures: { verified_closed: 0, unverified: 0 },
              data_quality: { access_policy_note: "Public read-only operational view active." },
              recent_incidents: [],
              recent_assignments: [],
              recent_closures: [],
              recent_audit: [],
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/api/v1/incidents/public-report") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "inc-pub-1",
              title: "Citizen Flood Report",
              description: "Road flooding observed",
              category: "flooding",
              hazard_type: "riverine_flood",
              severity: "moderate",
              status: "reported",
              verification_status: "unverified",
              source: "citizen_public_portal",
              evidence_references: [],
              is_test_data: false,
              version: 1,
              created_by: "citizen_public_portal",
              created_at: "2027-01-02T12:00:00Z",
              updated_at: "2027-01-02T12:00:00Z",
              history: [],
            }),
            { status: 201 }
          )
        );
      }
      if (url.includes("/api/v1/incidents")) {
        return Promise.resolve(
          new Response(JSON.stringify({ items: [], pagination: { total: 0, limit: 100, offset: 0 } }), {
            status: 200,
          })
        );
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });

    render(
      <OpsSessionProvider>
        <OperationsOverviewView />
        <IncidentsWorkspaceView />
      </OpsSessionProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/India Operational Command Overview/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Public Information Mode/i)).toBeInTheDocument();
    expect(screen.queryByText(/Authentication credentials required/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "+ Submit Citizen Report" }));
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Citizen Flood Report" } });
    fireEvent.change(screen.getByLabelText("Description"), {
      target: { value: "Road flooding observed near culvert." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit Incident Report" }));

    await waitFor(() => {
      expect(
        fetchSpy.mock.calls.some(([u]) => String(u).includes("/api/v1/incidents/public-report"))
      ).toBe(true);
    });
  });
});
