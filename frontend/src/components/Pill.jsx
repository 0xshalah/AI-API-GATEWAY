import React from "react";

const VARIANTS = {
  neutral: "gw-pill",
  success: "gw-pill gw-pill-success",
  danger: "gw-pill gw-pill-danger",
  warn: "gw-pill gw-pill-warn",
  muted: "gw-pill gw-pill-muted",
};

export default function Pill({
  children,
  variant = "neutral",
  testId,
  dot = false,
}) {
  return (
    <span className={VARIANTS[variant] || VARIANTS.neutral} data-testid={testId}>
      {dot && (
        <span
          className="gw-status-dot"
          style={
            variant === "danger"
              ? { background: "var(--accent-red)" }
              : variant === "warn"
                ? { background: "var(--accent-yellow)" }
                : variant === "muted"
                  ? { background: "var(--stone)" }
                  : undefined
          }
        />
      )}
      {children}
    </span>
  );
}
