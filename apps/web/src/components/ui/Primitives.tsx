import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode } from "react";

type ButtonVariant = "primary" | "secondary" | "tertiary" | "danger";

const buttonStyles: Record<ButtonVariant, string> = {
  primary:
    "border-accent bg-accent text-accent-fg shadow-sm hover:bg-accent-strong active:scale-[0.985]",
  secondary:
    "border-line-strong bg-surface-raised text-ink hover:bg-surface-hover active:scale-[0.985]",
  tertiary:
    "border-transparent bg-transparent text-ink-muted hover:bg-surface-hover hover:text-ink active:scale-[0.985]",
  danger:
    "border-danger-border bg-danger-bg text-danger-fg hover:brightness-95 active:scale-[0.985]",
};

export function Button({
  variant = "secondary",
  type = "button",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return (
    <button
      type={type}
      {...props}
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border px-3.5 text-[13px] font-medium transition-[background-color,border-color,color,transform] duration-150 disabled:cursor-not-allowed disabled:opacity-60 ${buttonStyles[variant]} ${className}`}
    />
  );
}

export function Card({ className = "", ...props }: HTMLAttributes<HTMLElement>) {
  return <section {...props} className={`panel ${className}`} />;
}

export function PageHeading({
  title,
  description,
  eyebrow,
  actions,
}: {
  title: string;
  description?: string;
  eyebrow?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
      <div className="min-w-0">
        {eyebrow && (
          <p className="mb-1.5 text-xs font-medium tracking-wide text-ink-muted">
            {eyebrow}
          </p>
        )}
        <h2 className="font-display text-2xl font-semibold leading-tight tracking-[-0.03em] text-ink sm:text-[1.75rem]">
          {title}
        </h2>
        {description && (
          <p className="mt-1.5 max-w-[65ch] text-sm leading-relaxed text-ink-muted">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </header>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-xl border border-dashed border-line-strong bg-surface-muted/40 px-5 py-10 text-center">
      <p className="text-sm font-medium text-ink">{title}</p>
      <p className="mx-auto mt-1.5 max-w-[50ch] text-xs leading-relaxed text-ink-muted">
        {description}
      </p>
    </div>
  );
}

export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`animate-pulse rounded-md bg-surface-muted ${className}`}
    />
  );
}

export function StatusBadge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "info" | "warning" | "critical" | "verified";
}) {
  const styles = {
    neutral: "border-line bg-neutral-bg text-neutral-fg",
    info: "border-info-border bg-info-bg text-info-fg",
    warning: "border-warn-border bg-warn-bg text-warn-fg",
    critical: "border-danger-border bg-danger-bg text-danger-fg",
    verified: "border-ok-border bg-ok-bg text-ok-fg",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${styles[tone]}`}
    >
      {children}
    </span>
  );
}

export function DialogFrame({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  return (
    <div
      className="fixed inset-0 z-50 grid place-items-center bg-black/55 p-4 backdrop-blur-[2px]"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className="w-full max-w-lg rounded-2xl border border-line-strong bg-surface-raised p-6 shadow-2xl"
      >
        <div className="mb-4 flex items-center justify-between gap-4 border-b border-line pb-3">
          <h2 className="text-lg font-semibold tracking-tight text-ink">{title}</h2>
          <Button variant="tertiary" aria-label="Close dialog" onClick={onClose}>
            Close
          </Button>
        </div>
        {children}
      </section>
    </div>
  );
}
