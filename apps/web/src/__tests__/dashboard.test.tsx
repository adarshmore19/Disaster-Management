import React from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import HomePage from "@/app/page";

describe("HomePage SentinelAI operations overview", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders SentinelAI brand identity, skip link, 112 notice, scope, and live backend/db status", async () => {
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

    expect(screen.getByRole("link", { name: "Skip to main workspace" })).toHaveAttribute(
      "href",
      "#main-workspace"
    );
    expect(screen.getAllByText(/SentinelAI/i).length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByRole("heading", { name: "National Disaster Intelligence Platform" })
    ).toBeInTheDocument();
    expect(screen.getByText(/India Emergency 112/i)).toBeInTheDocument();
    expect(
      screen.getByText(/National multi-hazard intelligence grounded in physical truth\./i)
    ).toBeInTheDocument();
    const pillars = within(screen.getByRole("region", { name: /Core Functional Pillars/i }));
    expect(pillars.getByRole("link", { name: /^PREDICT\b/ })).toHaveAttribute(
      "href",
      "/national/hazards"
    );
    expect(pillars.getByRole("link", { name: /^VISUALIZE\b/ })).toHaveAttribute(
      "href",
      "/national/map"
    );
    expect(pillars.getByRole("link", { name: /^COORDINATE\b/ })).toHaveAttribute(
      "href",
      "/operations"
    );
    expect(pillars.getByRole("link", { name: /^RESPOND\b/ })).toHaveAttribute(
      "href",
      "/incidents"
    );

    await waitFor(() => {
      expect(screen.getByText("Operational")).toBeInTheDocument();
      expect(screen.getByText("DATABASE_URL is not configured")).toBeInTheDocument();
    });

    // Verify interactive Wardha-Wainganga-Pranhita SVG schematic buttons update node benchmarks
    fireEvent.click(screen.getByRole("button", { name: "Bamni · Wardha" }));
    expect(screen.getByText(/Bamni \(Balharsha\) · Wardha River/i)).toBeInTheDocument();
    expect(screen.getByText(/WL 171\.50 m · DL 174\.00 m · HFL 176\.45 m/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Pauni · Wainganga" }));
    expect(screen.getByText(/Pauni · Wainganga River/i)).toBeInTheDocument();
    expect(screen.getByText(/WL 226\.73 m · DL 227\.73 m · HFL 237\.12 m/i)).toBeInTheDocument();
  });
});
