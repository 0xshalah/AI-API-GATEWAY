import React, { useState } from "react";
import { Check, Copy } from "lucide-react";

const TRAFFIC = [
  { color: "#ff5f57" },
  { color: "#febc2e" },
  { color: "#28c840" },
];

export default function CodeWindow({
  title,
  language = "bash",
  code,
  testId,
  copyable = true,
}) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="gw-code-well overflow-hidden" data-testid={testId}>
      <div
        className="flex items-center justify-between px-4 py-3"
        style={{ borderBottom: "1px solid var(--hairline)" }}
      >
        <div className="flex items-center gap-2">
          {TRAFFIC.map((d, i) => (
            <span
              key={i}
              className="gw-code-dot"
              style={{ background: d.color, opacity: 0.85 }}
            />
          ))}
          <span
            className="font-mono ml-3 text-[12px]"
            style={{ color: "var(--charcoal)" }}
          >
            {title || language}
          </span>
        </div>
        {copyable && (
          <button
            onClick={copy}
            className="gw-btn-outline flex items-center gap-1.5"
            data-testid={testId ? `${testId}-copy` : undefined}
            aria-label="copy code"
          >
            {copied ? (
              <Check size={14} style={{ color: "var(--accent-green)" }} />
            ) : (
              <Copy size={14} />
            )}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>
        )}
      </div>
      <pre
        className="font-mono text-[13px] leading-[1.6] px-5 py-4 overflow-x-auto"
        style={{ color: "var(--body)" }}
      >
        <code>{code}</code>
      </pre>
    </div>
  );
}
