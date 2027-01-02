"use client";
/* eslint-disable @next/next/no-img-element */

import React, { useEffect, useState } from "react";
import { StatusBadge } from "@/components/ui/Primitives";
import type { HistoricalDisasterImageItem } from "@/types/national";

function classificationLabel(cls: string): string {
  switch (cls) {
    case "EVENT_VERIFIED":
      return "Event Verified Photo";
    case "EVENT_ASSOCIATED":
      return "Event Associated";
    case "SATELLITE_EVIDENCE":
      return "Satellite Evidence";
    case "REGIONAL_CONTEXT":
      return "Regional Context";
    case "ILLUSTRATIVE_ONLY":
      return "Illustrative Only";
    default:
      return "Unverified";
  }
}

function classificationTone(
  cls: string
): "verified" | "warning" | "info" | "neutral" | "critical" {
  switch (cls) {
    case "EVENT_VERIFIED":
      return "verified";
    case "SATELLITE_EVIDENCE":
      return "info";
    case "EVENT_ASSOCIATED":
      return "warning";
    case "REGIONAL_CONTEXT":
    case "ILLUSTRATIVE_ONLY":
      return "neutral";
    default:
      return "warning";
  }
}

export function IncidentImageGallery({
  images,
}: {
  images: HistoricalDisasterImageItem[];
}) {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const [brokenIds, setBrokenIds] = useState<Record<string, boolean>>({});

  useEffect(() => {
    setActiveIndex(null);
  }, [images]);

  useEffect(() => {
    if (activeIndex === null) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setActiveIndex(null);
      if (e.key === "ArrowRight") {
        setActiveIndex((i) => (i === null ? null : (i + 1) % images.length));
      }
      if (e.key === "ArrowLeft") {
        setActiveIndex((i) => (i === null ? null : (i - 1 + images.length) % images.length));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [activeIndex, images.length]);

  if (!images || images.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-line bg-surface-muted/30 p-3.5 text-xs text-ink-muted">
        <p className="font-medium text-ink">Verified Incident Imagery</p>
        <p className="mt-1">No verified incident imagery available.</p>
      </div>
    );
  }

  const activeImage = activeIndex !== null ? images[activeIndex] ?? null : null;

  return (
    <div className="space-y-2.5" aria-label="Verified incident imagery gallery">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs font-semibold text-ink">
          Evidence Imagery ({images.length})
        </p>
        <span className="font-mono text-[10px] text-ink-muted">
          Strict Source &amp; License Provenance
        </span>
      </div>

      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        {images.map((img, idx) => {
          const thumbSrc = img.thumbnail_path || img.local_asset_path || img.source_url;
          const isUnavailable = img.is_broken || brokenIds[img.id];

          return (
            <div
              key={img.id}
              className="overflow-hidden rounded-lg border border-line bg-surface-raised"
            >
              <button
                type="button"
                onClick={() => setActiveIndex(idx)}
                className="group relative block h-32 w-full overflow-hidden bg-surface-muted text-left focus:outline-none focus:ring-2 focus:ring-focus"
                aria-label={`Inspect ${img.caption}`}
              >
                {isUnavailable ? (
                  <div className="flex h-full w-full flex-col items-center justify-center p-3 text-center text-[11px] text-ink-muted">
                    <span className="font-mono text-[10px] uppercase text-warn-fg">
                      Image Asset Unavailable
                    </span>
                    <span className="mt-1 line-clamp-2">{img.original_source}</span>
                  </div>
                ) : (
                  <img
                    src={thumbSrc}
                    alt={img.caption}
                    loading="lazy"
                    onError={() =>
                      setBrokenIds((prev) => ({ ...prev, [img.id]: true }))
                    }
                    className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
                  />
                )}
              </button>

              <div className="space-y-1.5 p-2.5 text-[11px]">
                <div className="flex flex-wrap items-center gap-1">
                  <StatusBadge tone={classificationTone(img.evidence_classification)}>
                    {classificationLabel(img.evidence_classification)}
                  </StatusBadge>
                  <StatusBadge tone={img.verification_status === "VERIFIED" ? "verified" : "warning"}>
                    {img.verification_status}
                  </StatusBadge>
                </div>
                <p className="line-clamp-2 font-medium text-ink">{img.caption}</p>
                <p className="font-mono text-[10px] text-ink-muted">
                  {img.capture_date ?? "Undated"} · {img.publisher}
                </p>
                <p className="truncate font-mono text-[10px] text-ink-muted">
                  License: {img.license}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      {activeImage && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Incident evidence image detail"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          onClick={() => setActiveIndex(null)}
        >
          <div
            className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-line bg-surface p-5 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
              <div className="flex flex-wrap items-center gap-1.5">
                <StatusBadge tone={classificationTone(activeImage.evidence_classification)}>
                  {classificationLabel(activeImage.evidence_classification)}
                </StatusBadge>
                <StatusBadge
                  tone={activeImage.verification_status === "VERIFIED" ? "verified" : "warning"}
                >
                  {activeImage.verification_status}
                </StatusBadge>
              </div>
              <div className="flex items-center gap-2">
                {images.length > 1 && (
                  <>
                    <button
                      type="button"
                      onClick={() =>
                        setActiveIndex((i) =>
                          i === null ? 0 : (i - 1 + images.length) % images.length
                        )
                      }
                      className="rounded-md border border-line px-2.5 py-1 text-xs text-ink hover:bg-surface-hover"
                    >
                      Prev
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setActiveIndex((i) => (i === null ? 0 : (i + 1) % images.length))
                      }
                      className="rounded-md border border-line px-2.5 py-1 text-xs text-ink hover:bg-surface-hover"
                    >
                      Next
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => setActiveIndex(null)}
                  className="rounded-md border border-line-strong bg-surface-raised px-3 py-1 text-xs font-medium text-ink hover:bg-surface-hover"
                >
                  Close
                </button>
              </div>
            </div>

            <div className="overflow-hidden rounded-xl border border-line bg-black/40">
              {activeImage.is_broken || brokenIds[activeImage.id] ? (
                <div className="flex h-64 items-center justify-center p-6 text-xs text-ink-muted">
                  Local or remote image asset failed to load; inspect verified source URL below.
                </div>
              ) : (
                <img
                  src={activeImage.local_asset_path || activeImage.source_url}
                  alt={activeImage.caption}
                  onError={() =>
                    setBrokenIds((prev) => ({ ...prev, [activeImage.id]: true }))
                  }
                  className="max-h-[55vh] w-full object-contain"
                />
              )}
            </div>

            <div className="mt-4 space-y-2 text-xs">
              <p className="text-sm font-semibold text-ink">{activeImage.caption}</p>
              {activeImage.description && (
                <p className="text-ink-muted">{activeImage.description}</p>
              )}
              <dl className="grid gap-2 border-t border-line pt-3 font-mono text-[11px] sm:grid-cols-2">
                <div>
                  <dt className="text-ink-muted">Original Source / Publisher</dt>
                  <dd className="text-ink">
                    {activeImage.original_source} ({activeImage.publisher})
                  </dd>
                </div>
                <div>
                  <dt className="text-ink-muted">Capture / Publication Date</dt>
                  <dd className="text-ink">
                    {activeImage.capture_date ?? "Unknown"} /{" "}
                    {activeImage.publication_date ?? "Unknown"}
                  </dd>
                </div>
                <div>
                  <dt className="text-ink-muted">Geographic Association</dt>
                  <dd className="text-ink">{activeImage.geographic_association ?? "Regional"}</dd>
                </div>
                <div>
                  <dt className="text-ink-muted">License &amp; Attribution</dt>
                  <dd className="text-ink">
                    {activeImage.license} · {activeImage.attribution}
                  </dd>
                </div>
              </dl>
              <div className="flex flex-wrap items-center gap-3 pt-2">
                <a
                  href={activeImage.source_page_url || activeImage.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-[11px] text-accent hover:underline"
                >
                  Open Original Archive Source ↗
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
