import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import { formatMs, formatNum } from "@/lib/format";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";

function Stat({ label, value, mono = true, testId, accent }) {
  return (
    <div className="gw-card p-6" data-testid={testId}>
      <div
        className="font-mono text-[11px] mb-3"
        style={{
          color: "var(--ash)",
          letterSpacing: "0.06em",
          textTransform: "uppercase",
        }}
      >
        {label}
      </div>
      <div
        className={mono ? "font-mono" : "serif"}
        style={{
          color: accent || "var(--ink)",
          fontSize: mono ? "28px" : "44px",
          lineHeight: 1.0,
          letterSpacing: mono ? "-0.01em" : "-0.02em",
        }}
      >
        {value}
      </div>
    </div>
  );
}

export default function Overview() {
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const { data } = await adminClient.get("/admin/usage");
      setUsage(data);
    } catch (e) {
      setError(e?.message || "Failed to load");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div data-testid="overview-page">
      <PageHeader
        eyebrow="Overview"
        title="Usage at a glance"
        subtitle="Aggregate request counts, latency, fallback usage, and per-alias breakdown for this gateway instance."
        actions={
          <button
            onClick={load}
            className="gw-btn-outline"
            data-testid="overview-refresh"
          >
            Refresh
          </button>
        }
      />

      <div className="px-10 py-8 max-w-[1200px]">
        {loading && (
          <div
            className="font-mono text-[13px]"
            style={{ color: "var(--ash)" }}
            data-testid="overview-loading"
          >
            Loading usage…
          </div>
        )}

        {error && (
          <div
            className="gw-card p-5 font-mono text-[13px]"
            style={{ color: "var(--accent-red)" }}
          >
            {error}
          </div>
        )}

        {usage && (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Stat
                label="Total requests"
                value={formatNum(usage.total_requests)}
                testId="stat-total"
              />
              <Stat
                label="Success rate"
                value={`${usage.success_rate}%`}
                accent={
                  usage.success_rate >= 95
                    ? "var(--accent-green)"
                    : usage.success_rate >= 70
                      ? "var(--accent-yellow)"
                      : "var(--accent-red)"
                }
                testId="stat-success-rate"
              />
              <Stat
                label="Avg latency"
                value={formatMs(usage.avg_latency_ms)}
                testId="stat-latency"
              />
              <Stat
                label="Errors"
                value={formatNum(usage.failed)}
                accent={usage.failed > 0 ? "var(--accent-red)" : undefined}
                testId="stat-errors"
              />
              <Stat
                label="Fallback used"
                value={formatNum(usage.fallback_used)}
                accent={
                  usage.fallback_used > 0 ? "var(--accent-yellow)" : undefined
                }
                testId="stat-fallback"
              />
              <Stat
                label="Total tokens"
                value={formatNum(usage.estimated_total_tokens)}
                testId="stat-tokens"
              />
            </div>

            <section className="mt-10">
              <h2
                className="serif mb-4"
                style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
              >
                By model alias
              </h2>
              <div className="gw-card overflow-hidden" data-testid="alias-breakdown">
                <table className="w-full text-[13px]">
                  <thead>
                    <tr
                      style={{
                        borderBottom: "1px solid var(--hairline-strong)",
                        color: "var(--ash)",
                      }}
                    >
                      <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                        Alias
                      </th>
                      <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                        Requests
                      </th>
                      <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                        Success
                      </th>
                      <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                        Avg latency
                      </th>
                      <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                        Tokens
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {usage.by_alias.length === 0 && (
                      <tr>
                        <td
                          colSpan={5}
                          className="px-5 py-6 text-center font-mono"
                          style={{ color: "var(--ash)" }}
                        >
                          No requests yet.
                        </td>
                      </tr>
                    )}
                    {usage.by_alias.map((row) => (
                      <tr
                        key={row.alias}
                        style={{
                          borderTop: "1px solid var(--hairline)",
                          color: "var(--body)",
                        }}
                      >
                        <td className="px-5 py-3">
                          <Pill variant="neutral">{row.alias}</Pill>
                        </td>
                        <td className="px-5 py-3 text-right font-mono">
                          {formatNum(row.count)}
                        </td>
                        <td className="px-5 py-3 text-right font-mono">
                          {formatNum(row.success)}
                        </td>
                        <td className="px-5 py-3 text-right font-mono">
                          {formatMs(row.avg_latency_ms)}
                        </td>
                        <td className="px-5 py-3 text-right font-mono">
                          {formatNum(row.total_tokens)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
}
