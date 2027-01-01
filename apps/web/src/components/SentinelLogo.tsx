import React, { useId } from "react";
import Image from "next/image";
import { BRAND_CONFIG } from "@/lib/brand";

interface SentinelShieldMarkProps {
  variant?: "app-icon" | "emblem";
  tone?: "auto" | "light" | "dark";
  className?: string;
}

/**
 * SentinelAI Shield Emblem matching the brand lockup & app monogram:
 * dark navy/white shield frame, orange-amber radar arcs & delta pointer, and hydro cyan river curves.
 */
export function SentinelShieldMark({
  variant = "emblem",
  tone = "auto",
  className = "h-8 w-8",
}: SentinelShieldMarkProps) {
  const uid = useId().replace(/:/g, "");
  const orangeGradId = `sentinel-orange-${uid}`;

  if (variant === "app-icon") {
    return (
      <Image
        src="/favicon.png"
        alt=""
        aria-hidden="true"
        width={36}
        height={36}
        unoptimized
        className={`rounded-lg object-contain ${className}`}
      />
    );
  }

  const shieldStrokeClass =
    tone === "dark"
      ? "stroke-[#ECEAE1]"
      : tone === "light"
        ? "stroke-[#252820]"
        : "stroke-[#252820] dark:stroke-[#ECEAE1]";

  return (
    <svg viewBox="0 0 64 64" fill="none" aria-hidden="true" className={className}>
      <defs>
        <linearGradient id={orangeGradId} x1="14" y1="16" x2="44" y2="38" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#FF5722" />
          <stop offset="100%" stopColor="#FFA000" />
        </linearGradient>
      </defs>
      <path
        d="M32 7L53 15V31.5C53 44.3 44 53 32 57.5C20 53 11 44.3 11 31.5V15L32 7Z"
        className={shieldStrokeClass}
        strokeWidth={3.2}
        strokeLinejoin="round"
      />
      <path
        d="M20.5 22.5C26.2 16.5 37.8 16.5 43.5 22.5"
        stroke={`url(#${orangeGradId})`}
        strokeWidth={3}
        strokeLinecap="round"
      />
      <path
        d="M25.2 27.4C28.9 23.5 35.1 23.5 38.8 27.4"
        stroke="#FFA000"
        strokeWidth={2.8}
        strokeLinecap="round"
      />
      <path
        d="M12.5 20.5C17.2 26.2 22.6 30.8 28.2 33.2"
        stroke="#FF5722"
        strokeWidth={2.8}
        strokeLinecap="round"
      />
      <path d="M32 28L37.8 39.5L32 36.9L26.2 39.5L32 28Z" fill={`url(#${orangeGradId})`} />
      <path
        d="M18.8 44.2C24.8 38.6 31 39.6 36.8 45C40.9 49 45.4 47 50.4 39"
        stroke="#00B4D8"
        strokeWidth={3.2}
        strokeLinecap="round"
      />
      <path
        d="M23 49.4C28.2 45.1 33.5 45.9 38.8 50.6"
        stroke="#00B4D8"
        strokeWidth={2.3}
        strokeLinecap="round"
      />
      <path
        d="M36.8 34.4C42.3 32.5 46.8 33.5 51 29.4"
        stroke="#00B4D8"
        strokeWidth={2.3}
        strokeLinecap="round"
      />
    </svg>
  );
}

interface SentinelWordmarkProps {
  tone?: "auto" | "light" | "dark";
  showTagline?: boolean;
  size?: "sm" | "md" | "lg";
}

/** Typographic SentinelAI lockup with orange AI accent (#FF5722) and accessible screen-reader text. */
export function SentinelWordmark({
  tone = "auto",
  showTagline = false,
  size = "sm",
}: SentinelWordmarkProps) {
  const leadColor =
    tone === "dark"
      ? "text-[#ECEAE1]"
      : tone === "light"
        ? "text-[#252820]"
        : "text-[#252820] dark:text-[#ECEAE1]";
  const taglineColor =
    tone === "dark"
      ? "text-hero-muted"
      : tone === "light"
        ? "text-ink-muted"
        : "text-ink-muted";
  const sizeClass =
    size === "lg"
      ? "text-xl sm:text-2xl font-bold tracking-[-0.03em]"
      : size === "md"
        ? "text-base font-bold tracking-[-0.02em]"
        : "text-[15px] font-bold tracking-[-0.02em]";

  return (
    <div className="min-w-0">
      <div className={`leading-none ${sizeClass}`}>
        <span className="sr-only">{BRAND_CONFIG.platformName}</span>
        <span aria-hidden="true" className={leadColor}>
          Sentinel
        </span>
        <span aria-hidden="true" className="text-[#FF5722]">
          AI
        </span>
      </div>
      {showTagline && (
        <p className={`mt-1 font-mono text-[10px] uppercase tracking-[0.14em] ${taglineColor}`}>
          {BRAND_CONFIG.tagline}
        </p>
      )}
    </div>
  );
}

