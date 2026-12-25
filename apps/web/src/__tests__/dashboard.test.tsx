import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import HomePage from "@/app/page";

describe("HomePage Phase 0 dashboard", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders console identity, 112 notice, scope, and live backend/db status", async () => {
    const fetchMock = vi.fn().mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/v1/health")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ok",
              service: "District Flood Action Console",
              version: "0.1.0",
              environment: "development",
              operational_mode: "simulation",
              emergency_number: "112",
              timestamp_utc: "2026-12-25T06:00:00Z",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            status: "unavailable",
            service: "District Flood Action Console",
            version: "0.1.0",
            timestamp_utc: "2026-12-25T06:00:00Z",
            checks: {
              database: {
                status: "unavailable",
                postgis_version: null,
                detail: "DATABASE_URL is not configured",
              },
            },
          }),
          { status: 503, headers: { "Content-Type": "application/json" } }
        )
      );
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<HomePage />);

    expect(
      screen.getByRole("heading", { name: "District Flood Action Console" })
    ).toBeInTheDocument();
    expect(screen.getByText(/India Emergency 112/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Which villages or wards need attention, in what order, and why\?/i)
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Operational")).toBeInTheDocument();
      expect(screen.getByText("DATABASE_URL is not configured")).toBeInTheDocument();
    });
  });
});

