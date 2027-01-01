import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from "react";

type ButtonVariant = "primary" | "secondary" | "tertiary" | "danger";
const buttonStyles: Record<ButtonVariant, string> = {
  primary: "border-accent bg-accent text-accent-fg hover:bg-accent-strong",
  secondary: "border-line-strong bg-surface-raised text-ink hover:bg-surface-hover",
  tertiary: "border-transparent bg-transparent text-ink-muted hover:bg-surface-hover hover:text-ink",
  danger: "border-danger-border bg-danger-bg text-danger-fg hover:brightness-95",
};
export function Button({ variant = "secondary", type = "button", className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return <button type={type} {...props} className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-[4px] border px-3 text-[13px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${buttonStyles[variant]} ${className}`} />;
}

export function Card({ className = "", ...props }: HTMLAttributes<HTMLElement>) {
  return <section {...props} className={`panel ${className}`} />;
}

export function PageHeading({ title, description, eyebrow, actions }: { title: string; description?: string; eyebrow?: string; actions?: ReactNode }) {
  return <header className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-4">
    <div className="min-w-0">{eyebrow && <p className="mb-1 font-mono text-[11px] font-semibold uppercase tracking-[.08em] text-ink-muted">{eyebrow}</p>}<h2 className="font-display text-[22px] font-semibold leading-tight tracking-tight text-ink">{title}</h2>{description && <p className="mt-1 max-w-[68ch] text-sm leading-relaxed text-ink-muted">{description}</p>}</div>{actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </header>;
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return <div className="border border-dashed border-line-strong px-4 py-8 text-center"><p className="text-sm font-medium">{title}</p><p className="mx-auto mt-1 max-w-[48ch] text-xs text-ink-muted">{description}</p></div>;
}

export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return <div aria-hidden="true" className={`animate-pulse rounded-[3px] bg-surface-muted ${className}`} />;
}

export function StatusBadge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "info" | "warning" | "critical" | "verified" }) {
  const styles = { neutral: "border-line-strong bg-neutral-bg text-neutral-fg", info: "border-info-border bg-info-bg text-info-fg", warning: "border-warn-border bg-warn-bg text-warn-fg", critical: "border-danger-border bg-danger-bg text-danger-fg", verified: "border-ok-border bg-ok-bg text-ok-fg" };
  return <span className={`inline-flex items-center gap-1 rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase ${styles[tone]}`}>{children}</span>;
}

export function DialogFrame({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  return <div className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4" role="presentation" onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}><section role="dialog" aria-modal="true" aria-label={title} className="w-full max-w-lg rounded-lg border border-line bg-surface-raised p-5 shadow-xl"><div className="mb-4 flex items-center justify-between"><h2 className="text-section">{title}</h2><Button aria-label="Close dialog" onClick={onClose}>Close</Button></div>{children}</section></div>;
}
