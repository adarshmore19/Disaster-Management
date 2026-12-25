"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { EmergencyBanner } from "@/components/EmergencyBanner";
import { ActivityIcon, MapLayersIcon, MenuIcon } from "@/components/Icons";
import { ThemeSwitcher } from "@/components/ThemeSwitcher";
import { clientEnv } from "@/lib/env";

interface NavItem {
  label: string;
  href: string;
  tag: string;
  Icon: React.ComponentType<{ className?: string }>;
}

const PRIMARY_NAV: NavItem[] = [
  { label: "Operations Overview", href: "/", tag: "STATUS", Icon: ActivityIcon },
  { label: "GIS Operations Map", href: "/map", tag: "PHASE 1.2", Icon: MapLayersIcon },
];

export function ConsoleShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <EmergencyBanner operationalMode={clientEnv.NEXT_PUBLIC_OPERATIONAL_MODE} />

      <header className="border-b border-line bg-surface">
        <div className="mx-auto max-w-[1600px] px-4 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3 py-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono uppercase tracking-wider text-ink-muted">
                <span>Chandrapur Control Desk</span>
                <span aria-hidden="true">·</span>
                <span>Godavari Basin · EPSG:32644</span>
              </div>
              <h1 className="mt-0.5 text-lg font-semibold tracking-tight text-ink sm:text-xl">
                District Flood Action Console
              </h1>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span className="hidden rounded-[3px] border border-line bg-surface-muted px-2 py-1 font-mono text-[11px] text-ink-muted md:inline-block">
                ENV: {clientEnv.NEXT_PUBLIC_APP_ENV}
              </span>
              <ThemeSwitcher />
              <button
                type="button"
                aria-expanded={mobileMenuOpen}
                aria-label="Toggle navigation menu"
                onClick={() => setMobileMenuOpen((v) => !v)}
                className="control-press inline-flex min-h-[36px] min-w-[36px] items-center justify-center rounded border border-line bg-surface-raised text-ink sm:hidden"
              >
                <MenuIcon className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div
            className={`${
              mobileMenuOpen ? "block" : "hidden"
            } border-t border-line py-2 sm:flex sm:items-center sm:justify-between sm:gap-4 sm:py-0`}
          >
            <nav aria-label="Console modules" className="flex flex-col gap-1 sm:flex-row sm:gap-1">
              {PRIMARY_NAV.map(({ label, href, tag, Icon }) => {
                const isActive = pathname === href;
                return (
                  <Link
                    key={href}
                    href={href}
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`control-press inline-flex min-h-[40px] items-center gap-2 border-b-2 px-3 py-2 text-xs font-medium ${
                      isActive
                        ? "border-accent bg-surface-raised/60 text-ink sm:bg-transparent"
                        : "border-transparent text-ink-muted hover:border-line-strong hover:text-ink"
                    }`}
                  >
                    <Icon
                      className={`h-3.5 w-3.5 ${isActive ? "text-accent" : "text-ink-muted"}`}
                    />
                    <span>{label}</span>
                    <span className="rounded-[2px] border border-line bg-surface-muted px-1.5 py-0.5 font-mono text-[10px] text-ink-muted">
                      {tag}
                    </span>
                  </Link>
                );
              })}
            </nav>

            <div className="mt-2 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-2 sm:mt-0 sm:border-t-0 sm:pt-0">
              <p className="font-mono text-[11px] text-ink-muted">
                Queued next: Flood Labels (1.3) · Ranking / Reports / Replay (Phase 4)
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1600px] space-y-5 px-4 py-5 sm:px-6">{children}</main>
    </div>
  );
}
