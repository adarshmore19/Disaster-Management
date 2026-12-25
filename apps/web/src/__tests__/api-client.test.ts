import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClientError, fetchSystemHealth, fetchSystemReadiness } from "@/lib/api-client";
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
});

