import React from "react";

export default function PageHeader({
  eyebrow,
  title,
  subtitle,
  actions,
  testId,
}) {
  return (
    <header
      className="px-10 pt-10 pb-8 relative"
      data-testid={testId}
      style={{ borderBottom: "1px solid var(--hairline)" }}
    >
      <div className="flex items-start justify-between gap-6 max-w-[1200px]">
        <div>
          {eyebrow && (
            <div
              className="font-mono text-[11px] mb-3"
              style={{
                color: "var(--ash)",
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              {eyebrow}
            </div>
          )}
          <h1
            className="serif"
            style={{
              color: "var(--ink)",
              fontSize: "44px",
              lineHeight: 1.0,
              letterSpacing: "-0.02em",
            }}
          >
            {title}
          </h1>
          {subtitle && (
            <p
              className="mt-3 max-w-[640px]"
              style={{ color: "var(--body)", fontSize: "15px", lineHeight: 1.6 }}
            >
              {subtitle}
            </p>
          )}
        </div>
        {actions && <div className="flex items-center gap-2">{actions}</div>}
      </div>
    </header>
  );
}
