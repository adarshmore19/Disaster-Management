import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "desktop-1920", width: 1920, height: 1080 },
  { name: "desktop-1440", width: 1440, height: 900 },
  { name: "laptop-1024", width: 1024, height: 768 },
  { name: "tablet-768", width: 768, height: 1024 },
  { name: "mobile-390", width: 390, height: 844 },
  { name: "mobile-360", width: 360, height: 800 },
] as const;

async function triggerScrollReveals(page: import("@playwright/test").Page) {
  await page.evaluate(async () => {
    const step = Math.max(window.innerHeight * 0.75, 450);
    for (let y = 0; y <= document.body.scrollHeight; y += step) {
      window.scrollTo(0, y);
      await new Promise((r) => setTimeout(r, 140));
    }
    window.scrollTo(0, document.body.scrollHeight);
    await new Promise((r) => setTimeout(r, 420));
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(350);
}

const CORE_ROUTES = [
  { path: "/", slug: "overview", heading: /National multi-hazard intelligence grounded in physical truth/i },
  { path: "/map", slug: "map", heading: /Locality Polygons|Chandrapur/i },
  { path: "/digital-twin", slug: "digital-twin", heading: /Spatial Evidence, Rust D8 HAND Relief/i },
  { path: "/predictions", slug: "predictions", heading: /Predictive ML Readiness/i },
  { path: "/operations", slug: "operations", heading: /India Operational Command Overview/i },
  { path: "/incidents", slug: "incidents", heading: /Incident Command Queue/i },
  { path: "/shelters", slug: "shelters", heading: /Shelter Registry/i },
  { path: "/resources", slug: "resources", heading: /Response Resource Registry/i },
  { path: "/assignments", slug: "assignments", heading: /Assignments & Coordination/i },
  { path: "/road-closures", slug: "road-closures", heading: /Road Closures/i },
  { path: "/imports", slug: "imports", heading: /Operational Data Import/i },
  { path: "/audit", slug: "audit", heading: /Immutable Operational Audit Ledger/i },
  { path: "/national", slug: "national-overview", heading: /National Disaster Intelligence/i },
  { path: "/national/map", slug: "national-map", heading: /India National Disaster Intelligence Map/i },
  { path: "/national/disasters", slug: "national-disasters", heading: /Historical Multi-Hazard Event Registry/i },
  { path: "/national/hazards", slug: "national-hazards", heading: /Multi-Hazard Intelligence & Modeling Architecture/i },
  { path: "/national/geography", slug: "national-geography", heading: /National Geography & Data Completeness/i },
  { path: "/national/sources", slug: "national-sources", heading: /Data Source Provenance & Ingestion Pipeline/i },
] as const;

test.describe("SentinelAI Website End-to-End QA", () => {
  test("loads all release routes without page errors, preserves single h1 & 112 banner, and switches themes", async ({
    page,
  }) => {
    const screenshotDir = process.env.PLAYWRIGHT_SCREENSHOT_DIR;
    if (screenshotDir) {
      fs.mkdirSync(screenshotDir, { recursive: true });
    }
    const pageErrors: string[] = [];
    const serverErrors: string[] = [];
    page.on("pageerror", (err) => pageErrors.push(String(err)));
    page.on("response", (res) => {
      if (res.status() >= 500) {
        serverErrors.push(`${res.status()} ${res.url()}`);
      }
    });

    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: /^Dark$/i }).first().click();
    await expect(page.locator("html")).toHaveClass(/\bdark\b/);

    // Verify theme-matched SVG cursor system & favicon assets resolve and bind properly
    for (const asset of [
      "/favicon.png",
      "/cursors/sentinel-dark.svg",
      "/cursors/sentinel-dark-hover.svg",
      "/cursors/sentinel-dark-crosshair.svg",
      "/cursors/sentinel-dark-grab.svg",
      "/cursors/sentinel-dark-grabbing.svg",
      "/cursors/sentinel-dark-wait.svg",
      "/cursors/sentinel-light.svg",
      "/cursors/sentinel-light-hover.svg",
      "/cursors/sentinel-light-crosshair.svg",
      "/cursors/sentinel-light-grab.svg",
      "/cursors/sentinel-light-grabbing.svg",
      "/cursors/sentinel-light-wait.svg",
    ]) {
      const res = await page.request.get(asset);
      expect(res.status(), `Asset ${asset} HTTP status`).toBe(200);
    }
    const darkBodyCursor = await page.evaluate(() => getComputedStyle(document.body).cursor);
    expect(darkBodyCursor).toContain("sentinel-dark.svg");
    const darkLinkCursor = await page.evaluate(() => {
      const link = document.querySelector('a[href="/map"]');
      return link ? getComputedStyle(link).cursor : "";
    });
    expect(darkLinkCursor).toContain("sentinel-dark-hover.svg");

    for (const route of CORE_ROUTES) {
      await page.goto(route.path, { waitUntil: "networkidle" });
      await expect(page.getByText(/India Emergency 112/i)).toBeVisible();
      await expect(page.locator("h1")).toHaveCount(1);
      await expect(page.getByText(route.heading).first()).toBeVisible();
      if (screenshotDir) {
        if (route.path === "/") {
          await triggerScrollReveals(page);
        }
        await page.screenshot({
          path: path.join(screenshotDir, `${route.slug}-dark.png`),
          fullPage: true,
        });
      }
    }

    // Sidebar collapse & expand toggle
    await page.goto("/", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Collapse sidebar" }).click();
    await expect(page.getByRole("button", { name: "Expand sidebar" })).toBeVisible();
    await page.getByRole("button", { name: "Expand sidebar" }).click();
    await expect(page.getByRole("button", { name: "Collapse sidebar" })).toBeVisible();

    // Theme switching Light -> capture Light theme on key pages -> Dark
    await page.getByRole("button", { name: /^Light$/i }).first().click();
    await expect(page.locator("html")).not.toHaveClass(/\bdark\b/);
    const lightBodyCursor = await page.evaluate(() => getComputedStyle(document.body).cursor);
    expect(lightBodyCursor).toContain("sentinel-light.svg");
    const lightLinkCursor = await page.evaluate(() => {
      const link = document.querySelector('a[href="/map"]');
      return link ? getComputedStyle(link).cursor : "";
    });
    expect(lightLinkCursor).toContain("sentinel-light-hover.svg");
    if (screenshotDir) {
      for (const route of [
        { path: "/", slug: "overview" },
        { path: "/map", slug: "map" },
        { path: "/digital-twin", slug: "digital-twin" },
        { path: "/predictions", slug: "predictions" },
        { path: "/operations", slug: "operations" },
      ]) {
        await page.goto(route.path, { waitUntil: "networkidle" });
        if (route.path === "/") {
          await triggerScrollReveals(page);
        }
        await page.screenshot({
          path: path.join(screenshotDir, `${route.slug}-light.png`),
          fullPage: true,
        });
      }
    }
    await page.getByRole("button", { name: /^Dark$/i }).first().click();
    await expect(page.locator("html")).toHaveClass(/\bdark\b/);

    expect(pageErrors).toEqual([]);
    expect(serverErrors).toEqual([]);
  });

  test("verifies /map and /digital-twin interactive rendering, layer toggles, and locality search", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    await page.goto("/map", { waitUntil: "networkidle" });
    const mapCanvas = page.locator("canvas").first();
    await expect(mapCanvas).toBeVisible();
    const mapBox = await mapCanvas.boundingBox();
    expect(mapBox && mapBox.width > 100 && mapBox.height > 100).toBeTruthy();

    const stationCheckbox = page.getByLabel(/Verified Stations/i);
    if (await stationCheckbox.count()) {
      await stationCheckbox.click();
      await stationCheckbox.click();
    }
    const mapSearch = page.getByPlaceholder(/Search village|locality/i).first();
    if (await mapSearch.count()) {
      await mapSearch.fill("Bamni");
      await page.waitForTimeout(200);
    }

    await page.goto("/digital-twin", { waitUntil: "networkidle" });
    const twinCanvas = page.locator("canvas").first();
    await expect(twinCanvas).toBeVisible();
    await expect(page.getByText(/12-Layer Evidence Registry/i)).toBeVisible();
    await expect(page.getByText(/blocked_missing_hydraulic_inputs/i)).toBeVisible();
    await page.fill("#twin-locality-search", "Chandsurla");
    await page.waitForTimeout(200);
  });

  test("enforces permission checks, safe disposable preview import validation, and audit filtering", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 1440, height: 900 });

    // Public Operations pages load cleanly without login wall
    for (const pubPath of ["/operations", "/incidents", "/shelters", "/resources", "/assignments", "/road-closures"]) {
      await page.goto(pubPath, { waitUntil: "networkidle" });
      await expect(page.getByText(/Authentication credentials required/i)).toHaveCount(0);
    }

    // National Disasters & Evidence Gallery verification (verified images + empty state)
    await page.goto("/national/disasters", { waitUntil: "networkidle" });
    await page.getByLabel(/Only show events with verified incident imagery/i).check();
    await page.waitForTimeout(350);
    await expect(page.getByText(/1 IMG|2 IMG|3 IMG/i).first()).toBeVisible();
    await page.getByText(/1 IMG|2 IMG|3 IMG/i).first().click();
    await expect(page.getByLabel(/Verified incident imagery gallery/i)).toBeVisible();
    await page.getByLabel(/Only show events with verified incident imagery/i).uncheck();

    // Unauthenticated /audit remains strictly protected (401)
    await page.goto("/audit", { waitUntil: "networkidle" });
    await expect(page.getByText(/Authentication credentials required/i)).toBeVisible();

    // Sign in as ddma_officer (dev password) via collapsible Officer Sign In bar on /operations
    await page.goto("/operations", { waitUntil: "networkidle" });
    await expect(page.getByText(/Public Information Mode/i)).toBeVisible();
    await page.getByRole("button", { name: /^Officer Sign In$/i }).click();
    await page.fill("#ops-login-username", "ddma_officer");
    await page.fill("#ops-login-password", "SentinelOps!2026");
    await page.getByRole("button", { name: /^Sign In$/i }).click();
    await expect(page.getByText(/Authenticated Session:/i)).toBeVisible();

    // Stage disposable synthetic CSV with swapped coordinates -> validation errors rendered, zero publishing
    await page.goto("/imports", { waitUntil: "networkidle" });
    const tag = Date.now().toString(36);
    await page.fill("#imp-file", `qa_preview_only_${tag}.csv`);
    await page.fill(
      "#imp-content",
      "name,address,capacity,current_occupancy,facility_type,has_water,lon,lat\n" +
        `QA Bad Bounds ${tag},Wardha Rd,100,0,school,true,19.85,79.35\n` +
        `QA Staged Only ${tag},Mul Rd,120,0,school,true,79.35,19.85`
    );
    await page.getByLabel(/Mark as synthetic test \/ drill fixture/i).check();
    await page.getByRole("button", { name: /Run Validation Preview/i }).click();

    const batchCard = page
      .locator("div")
      .filter({ hasText: `qa_preview_only_${tag}.csv` })
      .filter({ hasText: /outside Chandrapur bounds/i })
      .last();
    await expect(batchCard).toBeVisible();
    await expect(batchCard.getByText(/Test Fixture/i).first()).toBeVisible();

    // Audit filter UI works cleanly for authorized officer
    await page.goto("/audit", { waitUntil: "networkidle" });
    await page.fill('input[aria-label="Search audit actions"]', "operations.import_previewed");
    await page.waitForTimeout(300);
    await expect(page.getByText(/operations\.import_previewed/i).first()).toBeVisible();

    // Sign out cleanly
    await page.getByRole("button", { name: /Sign out/i }).first().click();
    await expect(page.getByRole("link", { name: /Operator sign in/i }).first()).toBeVisible();
  });

  test("verifies responsive zero horizontal overflow across 1920, 1440, 1024, 768, 390, and 360 viewports + Escape closes mobile drawer + reduced motion", async ({
    page,
  }) => {
    const screenshotDir = process.env.PLAYWRIGHT_SCREENSHOT_DIR;
    await page.emulateMedia({ reducedMotion: "reduce" });
    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      for (const pathUrl of ["/", "/map", "/digital-twin", "/operations", "/imports", "/audit", "/national", "/national/disasters", "/national/geography"]) {
        await page.goto(pathUrl, { waitUntil: "networkidle" });
        const hasOverflow = await page.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth + 1
        );
        expect(hasOverflow, `Overflow on ${pathUrl} at ${vp.name}`).toBe(false);
        if (screenshotDir && vp.width === 390 && (pathUrl === "/" || pathUrl === "/operations")) {
          if (pathUrl === "/") {
            await triggerScrollReveals(page);
          }
          await page.screenshot({
            path: path.join(screenshotDir, `${pathUrl === "/" ? "overview" : "operations"}-mobile-390.png`),
            fullPage: true,
          });
        }
      }
    }

    // Mobile drawer open + Escape closes it cleanly
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/", { waitUntil: "networkidle" });
    await page.getByRole("button", { name: "Open navigation" }).click();
    await expect(page.getByRole("button", { name: "Close navigation", exact: true })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button", { name: "Close navigation", exact: true })).toBeHidden();
  });
});
