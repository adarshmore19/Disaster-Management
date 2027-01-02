"use client";

import React, { useState } from "react";
import { useOpsSession } from "@/components/OpsSessionProvider";
import { changeOwnPassword } from "@/lib/api-client";

export function severityBadgeClass(severity: string): string {
  switch (severity) {
    case "critical":
      return "border-danger-border bg-danger-bg text-danger-fg";
    case "high":
      return "border-warn-border bg-warn-bg text-warn-fg";
    case "moderate":
      return "border-info-border bg-info-bg text-info-fg";
    default:
      return "border-line-strong bg-surface-muted text-ink";
  }
}

export function statusBadgeClass(value: string): string {
  switch (value) {
    case "verified":
    case "operational":
    case "available":
    case "completed":
    case "resolved":
    case "reopened":
      return "border-ok-border bg-ok-bg text-ok-fg";
    case "active":
    case "assigned":
    case "deployed":
    case "accepted":
    case "en_route":
    case "on_scene":
    case "in_progress":
    case "limited_capacity":
    case "partially_closed":
      return "border-info-border bg-info-bg text-info-fg";
    case "unverified":
    case "reported":
    case "under_review":
    case "pending":
    case "reserved":
      return "border-warn-border bg-warn-bg text-warn-fg";
    case "rejected":
    case "full":
    case "verified_closed":
    case "declined":
    case "cancelled":
    case "unavailable":
      return "border-danger-border bg-danger-bg text-danger-fg";
    default:
      return "border-line bg-surface-muted text-ink-muted";
  }
}

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString("en-IN", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function OperatorAuthPanel({ onSignedIn }: { onSignedIn?: () => void }) {
  const { session, signIn, signOut } = useOpsSession();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [showRotate, setShowRotate] = useState(false);
  const [showSignIn, setShowSignIn] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [rotateBusy, setRotateBusy] = useState(false);
  const [rotateNotice, setRotateNotice] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setAuthError(null);
    setRotateNotice(null);
    try {
      await signIn(username.trim(), password);
      setPassword("");
      onSignedIn?.();
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRotatePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    setRotateNotice(null);
    if (newPassword.length < 12) {
      setAuthError("New password must be at least 12 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setAuthError("New password and confirmation do not match.");
      return;
    }
    setRotateBusy(true);
    try {
      const res = await changeOwnPassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setShowRotate(false);
      setRotateNotice(
        `Password updated cleanly. Other active sessions revoked: ${res.revoked_other_sessions}.`
      );
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Password change failed.");
    } finally {
      setRotateBusy(false);
    }
  };

  if (session?.authenticated) {
    return (
      <div className="space-y-3 rounded-[6px] border border-ok-border/50 bg-ok-bg/40 px-4 py-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-0.5">
            <p className="font-semibold text-ok-fg">
              Authenticated Session: {session.full_name ?? session.username} ({session.role})
            </p>
            <p className="font-mono text-[11px] text-ink-muted">
              Method: {session.auth_method} · Active permissions: {session.permissions.length}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {session.auth_method === "cookie_session" && (
              <button
                type="button"
                onClick={() => {
                  setShowRotate((v) => !v);
                  setAuthError(null);
                }}
                className="min-h-[34px] rounded-[4px] border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover"
              >
                {showRotate ? "Cancel Rotation" : "Rotate Password"}
              </button>
            )}
            <button
              type="button"
              onClick={() => void signOut()}
              className="min-h-[34px] rounded-[4px] border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover"
            >
              Sign Out
            </button>
          </div>
        </div>

        {rotateNotice && (
          <p role="status" className="rounded-[4px] border border-ok-border bg-surface-raised px-3 py-2 text-ok-fg">
            {rotateNotice}
          </p>
        )}
        {authError && (
          <p role="alert" className="rounded-[4px] border border-danger-border bg-danger-bg px-3 py-2 text-danger-fg">
            {authError}
          </p>
        )}

        {showRotate && session.auth_method === "cookie_session" && (
          <form
            onSubmit={(e) => void handleRotatePassword(e)}
            className="grid gap-2 border-t border-line pt-3 sm:grid-cols-4"
          >
            <input
              type="password"
              required
              aria-label="Current password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Current password"
              className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
            />
            <input
              type="password"
              required
              minLength={12}
              aria-label="New password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password (min 12 chars)"
              className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
            />
            <input
              type="password"
              required
              minLength={12}
              aria-label="Confirm new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Confirm new password"
              className="min-h-[34px] rounded-[4px] border border-line bg-surface-raised px-2.5 text-xs text-ink"
            />
            <button
              type="submit"
              disabled={rotateBusy}
              className="min-h-[34px] rounded-[4px] border border-accent bg-accent px-3 text-xs font-medium text-accent-fg disabled:opacity-60"
            >
              {rotateBusy ? "Updating..." : "Save Password"}
            </button>
          </form>
        )}
      </div>
    );
  }

  return (
    <div className="rounded-[6px] border border-line bg-surface p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center rounded-[2px] border border-accent/40 bg-accent/10 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-accent">
              Public Information Mode
            </span>
            <h3 className="text-xs font-semibold text-ink">
              Open National Disaster Intelligence &amp; Operations Read Access
            </h3>
          </div>
          <p className="text-[11px] text-ink-muted">
            Verified incidents, shelters, resource summaries, and closures are publicly viewable.
            Mutations, private PII, contacts, and audit trails require authenticated officer access.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowSignIn((v) => !v)}
          className="min-h-[34px] shrink-0 rounded-[4px] border border-line-strong bg-surface-raised px-3 text-xs font-medium text-ink hover:bg-surface-hover"
        >
          {showSignIn ? "Hide Officer Sign In" : "Officer Sign In"}
        </button>
      </div>

      {showSignIn && (
        <form onSubmit={(e) => void handleLogin(e)} className="border-t border-line pt-3 space-y-3">
          <div className="flex flex-wrap items-end gap-2">
            <div className="min-w-[160px] flex-1">
              <label htmlFor="ops-login-username" className="block font-mono text-[10px] text-ink-muted">
                Username or Email
              </label>
              <input
                id="ops-login-username"
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="e.g. ddma_officer"
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <div className="min-w-[160px] flex-1">
              <label htmlFor="ops-login-password" className="block font-mono text-[10px] text-ink-muted">
                Password
              </label>
              <input
                id="ops-login-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="mt-1 w-full rounded-[4px] border border-line bg-surface-raised px-2.5 py-1.5 text-xs text-ink"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="min-h-[34px] rounded-[4px] border border-accent bg-accent px-4 text-xs font-medium text-accent-fg hover:bg-accent-strong disabled:opacity-60"
            >
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </div>

          {authError && (
            <p role="alert" className="text-xs text-danger-fg">
              {authError}
            </p>
          )}
        </form>
      )}
    </div>
  );
}

export function AccessModeBanner({
  canMutate,
  publicNotice,
  restrictedNotice,
}: {
  canMutate: boolean;
  publicNotice: string;
  restrictedNotice: string;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-[6px] border border-line bg-surface px-3.5 py-2 text-[11px]">
      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center rounded-[2px] border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider ${
            canMutate
              ? "border-ok-border bg-ok-bg/40 text-ok-fg"
              : "border-accent/40 bg-accent/10 text-accent"
          }`}
        >
          {canMutate ? "Officer Session Active" : "Public Read-Only View"}
        </span>
        <span className="text-ink-muted">{canMutate ? restrictedNotice : publicNotice}</span>
      </div>
      {!canMutate && (
        <span className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
          Officer Access Required for Writes
        </span>
      )}
    </div>
  );
}

