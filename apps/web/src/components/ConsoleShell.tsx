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
  ConfluenceBeaconIcon,
  DatabaseIcon,
  MapLayersIcon,
  MenuIcon,
  XIcon,
} from "@/components/Icons";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { ThemeSwitcher } from "@/components/ThemeSwitcher";
import { BRAND_CONFIG } from "@/lib/brand";
import { clientEnv } from "@/lib/env";
import { MOTION_SPRING_SNAPPY } from "@/lib/motion";

interface NavItem {
  label: string;
  href: string;
  tag: string;
  Icon: React.ComponentType<{ className?: string }>;
}

const PRIMARY_NAV: NavItem[] = [
  { label: "Overview", href: "/", tag: "CORE", Icon: ActivityIcon },
  { label: "Operations", href: "/operations", tag: "EOC", Icon: ActivityIcon },
  { label: "Incidents", href: "/incidents", tag: "OPS", Icon: AlertTriangleIcon },
  { label: "Shelters", href: "/shelters", tag: "OPS", Icon: DatabaseIcon },
  { label: "Resources", href: "/resources", tag: "OPS", Icon: DatabaseIcon },
  { label: "Assignments", href: "/assignments", tag: "OPS", Icon: ActivityIcon },
  { label: "Road Closures", href: "/road-closures", tag: "OPS", Icon: AlertTriangleIcon },
  { label: "Imports", href: "/imports", tag: "DATA", Icon: DatabaseIcon },
  { label: "Digital Twin", href: "/digital-twin", tag: "TWIN", Icon: MapLayersIcon },
  { label: "Predictions", href: "/predictions", tag: "ML", Icon: AlertTriangleIcon },
  { label: "GIS Map", href: "/map", tag: "GIS", Icon: MapLayersIcon },
  { label: "Audit", href: "/audit", tag: "LOG", Icon: DatabaseIcon },
];

export function ConsoleShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { session, signOut } = useOpsSession();

  useEffect(() => {
    if (!mobileMenuOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileMenuOpen]);

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <a
        href="#main-workspace"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-[4px] focus:border focus:border-focus focus:bg-surface-raised focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-ink focus:shadow-md"
      >
        Skip to main workspace
      </a>

      <EmergencyBanner
        operationalMode={clientEnv.NEXT_PUBLIC_OPERATIONAL_MODE}
        emergencyNumber={BRAND_CONFIG.emergencyNumber}
      />

      <header className="border-b border-line bg-surface">
        <div className="mx-auto max-w-[1600px] px-4 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3 py-3">
            <div className="flex min-w-0 items-center gap-3">
              <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-[4px] border border-line-strong bg-surface-raised text-accent">
                <ConfluenceBeaconIcon className="h-5 w-5" />
              </span>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 font-mono text-[11px] uppercase tracking-[0.12em] text-ink-muted">
                  <span className="font-semibold text-accent">{BRAND_CONFIG.platformName}</span>
                  <span aria-hidden="true" className="hidden sm:inline">
                    ·
                  </span>
                  <span className="w-full sm:w-auto">{BRAND_CONFIG.regionLabel}</span>
                  <span aria-hidden="true" className="hidden sm:inline">
                    ·
                  </span>
                  <span className="hidden sm:inline">{BRAND_CONFIG.storageCrs}</span>
                </div>
                <h1 className="font-display mt-0.5 truncate text-lg font-semibold tracking-tight text-ink sm:text-[22px]">
                  {BRAND_CONFIG.deploymentName}
                </h1>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {session?.authenticated ? (
                <div className="flex flex-wrap items-center gap-2 rounded-[4px] border border-ok-border/50 bg-ok-bg/60 px-2.5 py-1 text-[11px] text-ok-fg">
                  <span className="font-medium">
                    {session.full_name ?? session.username ?? session.actor_id}
                  </span>
                  <span className="rounded-[2px] border border-ok-border/60 px-1 py-0.5 font-mono text-[9px] uppercase">
                    {session.role}
                  </span>
                  <button
                    type="button"
                    onClick={() => void signOut()}
                    className="ml-1 font-mono text-[10px] underline hover:opacity-80"
                  >
                    Sign Out
                  </button>
                </div>
              ) : (
                <Link
                  href="/operations"
                  className="rounded-[4px] border border-line bg-surface-muted px-2.5 py-1.5 font-mono text-[11px] text-ink-muted transition-colors hover:border-line-strong hover:text-ink"
                >
                  {session ? `Role: ${session.role}` : "Operator Sign In"}
                </Link>
              )}

              <ThemeSwitcher />
              <button
                type="button"
                aria-expanded={mobileMenuOpen}
                aria-controls="console-primary-nav"
                aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
                onClick={() => setMobileMenuOpen((v) => !v)}
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-[4px] border border-line bg-surface-raised text-ink transition-colors hover:border-line-strong lg:hidden"
              >
                {mobileMenuOpen ? <XIcon className="h-4 w-4" /> : <MenuIcon className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <div
            id="console-primary-nav"
            className={`${
              mobileMenuOpen ? "block" : "hidden"
            } border-t border-line py-2 lg:flex lg:items-center lg:justify-between lg:gap-4 lg:py-0`}
          >
            <nav
              aria-label="Console modules"
              className="flex flex-col gap-1 lg:flex-row lg:flex-wrap lg:gap-0.5"
            >
              {PRIMARY_NAV.map(({ label, href, tag, Icon }) => {
                const currentPath = pathname ?? "";
                const isActive =
                  href === "/"
                    ? currentPath === "/"
                    : currentPath === href || currentPath.startsWith(`${href}/`);
                return (
                  <Link
                    key={href}
                    href={href}
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`relative inline-flex min-h-[40px] shrink-0 items-center gap-1 px-2 py-1.5 text-xs font-medium transition-colors ${
                      isActive ? "text-ink" : "text-ink-muted hover:text-ink"
                    }`}
                  >
                    <Icon
                      className={`h-3.5 w-3.5 ${isActive ? "text-accent" : "text-ink-muted"}`}
                    />
                    <span>{label}</span>
                    <span className="rounded-[2px] border border-line bg-surface-muted px-1 py-0.5 font-mono text-[9px] text-ink-muted">
                      {tag}
                    </span>
                    {isActive && (
                      <motion.span
                        layoutId="console-nav-indicator"
                        transition={MOTION_SPRING_SNAPPY}
                        className="absolute inset-x-2 bottom-0 h-[2px] bg-accent"
                      />
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>
        </div>
      </header>

      <main
        id="main-workspace"
        tabIndex={-1}
        className="mx-auto max-w-[1600px] space-y-6 px-4 py-6 outline-none sm:px-6"
      >
        {children}
      </main>
    </div>
  );
}
