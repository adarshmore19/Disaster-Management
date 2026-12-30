import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WeatherChart } from "@/components/Hydrometeorology/WeatherChart";

describe("WeatherChart", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders loading skeleton, sorts daily rainfall chronologically, and toggles table view", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            items: [
              {
                id: "2",
                observation_date: "2026-07-16T00:00:00Z",
                locality_id: 42,
                locality_name: "Bamni",
                value_mm: 64.2,
                source_dataset: "IMD_GRID",
                grid_coverage_fraction: 1.0,
                validation_status: "validated",
              },
              {
                id: "1",
                observation_date: "2026-07-14T00:00:00Z",
                locality_id: 42,
                locality_name: "Bamni",
                value_mm: 18.0,
                source_dataset: "IMD_GRID",
                grid_coverage_fraction: 1.0,
                validation_status: "validated",
              },
            ],
            pagination: { total: 2, limit: 100, offset: 0 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
    );

    render(<WeatherChart localityId={42} />);

    expect(screen.getByLabelText("Loading rainfall observations")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/Daily Rainfall Observations \(mm\)/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("img", { name: /Daily rainfall bar chart over 2 days/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Table View" }));
    const rows = screen.getAllByRole("row");
    expect(rows[1]).toHaveTextContent("2026-07-14");
    expect(rows[1]).toHaveTextContent("18.0");
    expect(rows[2]).toHaveTextContent("2026-07-16");
    expect(rows[2]).toHaveTextContent("64.2");
  });

  it("renders empty state when zero observations are returned", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            items: [],
            pagination: { total: 0, limit: 100, offset: 0 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
    );

    render(<WeatherChart localityId={42} />);

    await waitFor(() => {
      expect(
        screen.getByText(/No rainfall observations recorded for this selection/i)
      ).toBeInTheDocument();
    });
  });

  it("renders error alert and retries on failure", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("network down"))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            items: [
              {
                id: "1",
                observation_date: "2026-07-14T00:00:00Z",
                locality_id: 42,
                locality_name: "Bamni",
                value_mm: 22.5,
                source_dataset: "IMD_GRID",
                grid_coverage_fraction: 1.0,
                validation_status: "validated",
              },
            ],
            pagination: { total: 1, limit: 100, offset: 0 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );
    vi.stubGlobal("fetch", fetchMock);

    render(<WeatherChart localityId={42} />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Error loading rainfall observations/i);
    });

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));

    await waitFor(() => {
      expect(screen.getByText(/1 day\(s\) · Source: IMD_GRID/i)).toBeInTheDocument();
    });
  });
});

