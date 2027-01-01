"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { motion } from "motion/react";
import { EmergencyBanner } from "@/components/EmergencyBanner";
import {
  ActivityIcon,
  AlertTriangleIcon,
  CheckCircleIcon,
  ChevronRightIcon,
  CompassIcon,
  ConfluenceBeaconIcon,
  CrosshairIcon,
  DatabaseIcon,
  DownloadIcon,
  FileCheckIcon,
  MapLayersIcon,
  MenuIcon,
  RefreshIcon,
  XIcon,
} from "@/components/Icons";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { ThemeSwitcher } from "@/components/ThemeSwitcher";
import { BRAND_CONFIG } from "@/lib/brand";
import { clientEnv } from "@/lib/env";
import { MOTION_SPRING_SNAPPY } from "@/lib/motion";

const NAV_GROUPS = [
  {
    title: "Situational Core",
    items: [
      { label: "Overview", href: "/", Icon: ActivityIcon },
      { label: "GIS Map", href: "/map", Icon: MapLayersIcon },
      { label: "Digital Twin", href: "/digital-twin", Icon: CompassIcon },
      { label: "Predictions", href: "/predictions", Icon: RefreshIcon },
    ],
  },
  {
    title: "Emergency Operations",
    items: [
      { label: "Command Center", href: "/operations", Icon: AlertTriangleIcon },
      { label: "Incidents", href: "/incidents", Icon: FileCheckIcon },
      { label: "Shelters", href: "/shelters", Icon: CheckCircleIcon },
      { label: "Resources", href: "/resources", Icon: DatabaseIcon },
      { label: "Assignments", href: "/assignments", Icon: RefreshIcon },
      { label: "Road Closures", href: "/road-closures", Icon: CrosshairIcon },
    ],
  },
  {
    title: "Governance",
    items: [
      { label: "Data Imports", href: "/imports", Icon: DownloadIcon },
      { label: "Audit Logs", href: "/audit", Icon: FileCheckIcon },
    ],
  },
];

function resolveBreadcrumbLabel(pathname: string): string {
  if (pathname.startsWith("/incidents/")) {
    return "Incidents / Detail";
  }
  const allItems = NAV_GROUPS.flatMap((g) => g.items);
  const exact = allItems.find((item) => item.href === pathname);
  if (exact) return exact.label;
  const prefix = allItems.find((item) => item.href !== "/" && pathname.startsWith(`${item.href}/`));
  return prefix?.label ?? "Command";
}

export function ConsoleShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() ?? "/";
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { session, signOut } = useOpsSession();

  useEffect(() => {
    const syncBannerHeight = () => {
      const banner = document.querySelector<HTMLElement>(
        '[aria-label="Emergency and operational boundary notice"]'
      );
      if (banner) {
        document.documentElement.style.setProperty(
          "--emergency-banner-height",
          `${banner.getBoundingClientRect().height}px`
        );
      }
    };
    syncBannerHeight();
    window.addEventListener("resize", syncBannerHeight);
    return () => window.removeEventListener("resize", syncBannerHeight);
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  const openMobileNavigation = () => {
    const banner = document.querySelector<HTMLElement>(
      '[aria-label="Emergency and operational boundary notice"]'
    );
    if (banner) {
      document.documentElement.style.setProperty(
        "--emergency-banner-height",
        `${banner.getBoundingClientRect().height}px`
      );
    }
    setMobileOpen(true);
  };

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <a
        href="#main-workspace"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[60] focus:rounded-[4px] focus:border focus:border-focus focus:bg-surface-raised focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-ink"
      >
        Skip to main workspace
      </a>

      <EmergencyBanner
        operationalMode={clientEnv.NEXT_PUBLIC_OPERATIONAL_MODE}
        emergencyNumber={BRAND_CONFIG.emergencyNumber}
      />

      <div className="flex min-h-[calc(100vh-36px)]">
        <aside
          aria-label="Primary console sidebar"
          className={`${collapsed ? "w-[72px]" : "w-[248px]"} ${
            mobileOpen
              ? "fixed inset-x-0 bottom-0 top-[var(--emergency-banner-height,76px)] z-40 flex max-w-[280px]"
              : "hidden"
          } shrink-0 flex-col border-r border-line bg-surface transition-[width] duration-300 lg:sticky lg:top-0 lg:flex lg:h-screen lg:max-w-none`}
        >
          <div
            className={`flex h-[68px] items-center border-b border-line ${
              collapsed ? "justify-center gap-1 px-2" : "gap-3 px-4"
            }`}
          >
            <span
              className={`flex shrink-0 items-center justify-center rounded-[4px] bg-accent text-accent-fg ${
                collapsed ? "h-8 w-8" : "h-9 w-9"
              }`}
            >
              <ConfluenceBeaconIcon className="h-5 w-5" />
            </span>
            {!collapsed && (
              <div className="min-w-0">
                <div className="font-semibold tracking-tight text-ink">
                  {BRAND_CONFIG.platformName}
                </div>
                <div className="truncate font-mono text-[11px] text-ink-muted">
                  {BRAND_CONFIG.regionLabel}
                </div>
              </div>
            )}
            <button
              type="button"
              className={`hidden shrink-0 items-center justify-center rounded-[4px] text-ink-muted hover:bg-surface-hover hover:text-ink lg:inline-flex ${
                collapsed ? "h-8 w-6" : "ml-auto h-9 w-9"
              }`}
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              <ChevronRightIcon
                className={`h-4 w-4 transition-transform ${collapsed ? "" : "rotate-180"}`}
              />
            </button>
            <button
              type="button"
              className="ml-auto inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-[4px] p-2 text-ink-muted hover:bg-surface-hover lg:hidden"
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
            >
              <XIcon className="h-4 w-4" />
            </button>
          </div>

          <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-4">
            {NAV_GROUPS.map((group) => (
              <section key={group.title} className="mb-5">
                <h2
                  className={`${
                    collapsed ? "sr-only" : "px-2"
                  } mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-ink-muted`}
                >
                  {group.title}
                </h2>
                <div className="space-y-1">
                  {group.items.map(({ label, href, Icon }) => {
                    const active =
                      href === "/"
                        ? pathname === "/"
                        : pathname === href || pathname.startsWith(`${href}/`);
                    return (
                      <Link
                        key={href}
                        href={href}
                        title={collapsed ? label : undefined}
                        aria-label={label}
                        aria-current={active ? "page" : undefined}
                        onClick={() => setMobileOpen(false)}
                        className={`relative flex min-h-10 items-center gap-3 rounded-[4px] px-2.5 text-[13px] transition-colors ${
                          collapsed ? "justify-center px-0" : ""
                        } ${
                          active
                            ? "bg-accent/10 font-medium text-accent"
                            : "text-ink-muted hover:bg-surface-hover hover:text-ink"
                        }`}
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        {!collapsed && <span className="truncate">{label}</span>}
                        {active && (
                          <motion.span
                            layoutId="nav-active"
                            transition={MOTION_SPRING_SNAPPY}
                            className="absolute inset-y-2 left-0 w-[2px] rounded-full bg-accent"
                          />
                        )}
                      </Link>
                    );
                  })}
                </div>
              </section>
            ))}
          </nav>

          <div className="border-t border-line p-3">
            {!collapsed && (
              <div className="mb-3 space-y-1.5">
                <p className="font-mono text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
                  Appearance
                </p>
                <ThemeSwitcher />
              </div>
            )}
            <div className={`flex items-center gap-2 text-xs text-ink-muted ${collapsed ? "justify-center" : ""}`}>
              {session?.authenticated ? (
                collapsed ? (
                  <button
                    type="button"
                    onClick={() => void signOut()}
                    title={`Sign out (${session.username ?? session.role})`}
                    aria-label={`Sign out ${session.username ?? session.role}`}
                    className="inline-flex h-9 w-9 items-center justify-center rounded-[4px] border border-ok-border/60 bg-ok-bg font-mono text-[11px] font-semibold uppercase text-ok-fg hover:brightness-95"
                  >
                    {(session.username ?? session.role).slice(0, 2)}
                  </button>
                ) : (
                  <>
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium text-ink">
                        {session.full_name ?? session.username ?? session.actor_id}
                      </p>
                      <p className="truncate font-mono text-[10px] uppercase text-ok-fg">
                        {session.role}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => void signOut()}
                      className="shrink-0 rounded-[3px] border border-line px-2 py-1 font-mono text-[11px] text-ink hover:bg-surface-hover"
                    >
                      Sign out
                    </button>
                  </>
                )
              ) : (
                <Link
                  href="/operations"
                  title={collapsed ? "Operator sign in" : undefined}
                  aria-label="Operator sign in"
                  onClick={() => setMobileOpen(false)}
                  className={`inline-flex min-h-9 items-center justify-center rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs font-medium text-ink transition-colors hover:border-line-strong hover:bg-surface-hover ${
                    collapsed ? "w-9 px-0 font-mono text-[10px]" : "w-full"
                  }`}
                >
                  {collapsed ? "ID" : "Operator sign in"}
                </Link>
              )}
            </div>
          </div>
        </aside>

        {mobileOpen && (
          <button
            type="button"
            aria-label="Close navigation overlay"
            className="fixed inset-x-0 bottom-0 top-[var(--emergency-banner-height,76px)] z-30 bg-black/40 lg:hidden"
            onClick={() => setMobileOpen(false)}
          />
        )}

        <div className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 flex h-[68px] items-center justify-between gap-3 border-b border-line bg-surface px-4 sm:px-6">
            <div className="flex min-w-0 items-center gap-2">
              <button
                type="button"
                onClick={openMobileNavigation}
                className="inline-flex min-h-[44px] min-w-[44px] shrink-0 items-center justify-center rounded-[4px] p-2 hover:bg-surface-hover lg:hidden"
                aria-label="Open navigation"
              >
                <MenuIcon className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <p className="truncate font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  {BRAND_CONFIG.platformName} / {resolveBreadcrumbLabel(pathname)}
                </p>
                <h1 className="max-w-[190px] truncate text-sm font-semibold text-ink sm:max-w-none">
                  {BRAND_CONFIG.deploymentName}
                </h1>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-3">
              <span className="hidden rounded-[2px] border border-line bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-ink-muted sm:inline-block">
                {BRAND_CONFIG.storageCrs}
              </span>
              <span className="hidden text-xs text-ink-muted xl:block">
                Human decision authority retained
              </span>
              <div className="lg:hidden">
                <ThemeSwitcher />
              </div>
            </div>
          </header>

          <main
            id="main-workspace"
            tabIndex={-1}
            className="mx-auto max-w-[1600px] space-y-6 px-4 py-6 outline-none sm:px-6 lg:px-8"
          >
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
