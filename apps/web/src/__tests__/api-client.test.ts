import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ApiClientError,
  fetchHydrometeorologyAvailability,
  fetchRainfallObservations,
  fetchSystemHealth,
  fetchSystemReadiness,
  submitReconciliationDecision,
} from "@/lib/api-client";
import { parseClientEnv } from "@/lib/env";

describe("client environment validation", () => {
  it("applies safe defaults when optional env vars are omitted", () => {
    const parsed = parseClientEnv({});
    expect(parsed.NEXT_PUBLIC_API_BASE_URL).toBe("http://localhost:8000");
    expect(parsed.NEXT_PUBLIC_APP_ENV).toBe("development");
    expect(parsed.NEXT_PUBLIC_OPERATIONAL_MODE).toBe("simulation");
  });

  it("rejects malformed API base URLs", () => {
    expect(() =>
      parseClientEnv({ NEXT_PUBLIC_API_BASE_URL: "not-a-valid-url" })
    ).toThrow();
  });
});

describe("API client", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("parses structured 503 readiness responses instead of masking dependency state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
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
                detail: "PostgreSQL connection failed",
              },
            },
          }),
          { status: 503, headers: { "Content-Type": "application/json" } }
        )
      )
    );

    const result = await fetchSystemReadiness("http://localhost:8000");
    expect(result.httpStatus).toBe(503);
    expect(result.data.status).toBe("unavailable");
    expect(result.data.checks.database?.detail).toBe("PostgreSQL connection failed");
  });

  it("throws ApiClientError when the backend is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    await expect(fetchSystemHealth("http://localhost:8000")).rejects.toBeInstanceOf(
      ApiClientError
    );
  });

  it("rejects immediately when passed an already-aborted AbortSignal", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const controller = new AbortController();
    controller.abort();

    await expect(
      fetchSystemHealth("http://localhost:8000", controller.signal)
    ).rejects.toMatchObject({ code: "aborted" });
    await expect(
      submitReconciliationDecision(
        1,
        { action: "confirm", decided_by: "op" },
        "http://localhost:8000",
        controller.signal
      )
    ).rejects.toMatchObject({ code: "aborted" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("throws schema_mismatch ApiClientError when Zod validation fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ unexpected: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      )
    );

    await expect(
      fetchHydrometeorologyAvailability("http://localhost:8000")
    ).rejects.toMatchObject({
      status: 502,
      code: "schema_mismatch",
    });
  });

  it("fetches and validates paginated rainfall observations", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            items: [
              {
                id: "obs-1",
                observation_date: "2026-07-14T00:00:00Z",
                locality_id: 42,
                locality_name: "Bamni",
                value_mm: 48.5,
                source_dataset: "IMD_GRID",
                grid_coverage_fraction: 1.0,
                validation_status: "validated",
              },
            ],
            pagination: { total: 1, limit: 100, offset: 0 },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      )
    );

    const res = await fetchRainfallObservations({ locality_id: 42 }, "http://localhost:8000");
    expect(res.items).toHaveLength(1);
    expect(res.items[0]?.value_mm).toBe(48.5);
  });
});
