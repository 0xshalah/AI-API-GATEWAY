import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import { formatMs, formatTime } from "@/lib/format";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";

const PAGE_SIZE = 25;

function statusVariant(code) {
  if (code >= 200 && code < 300) return "success";
  if (code >= 400 && code < 500) return "warn";
  if (code >= 500) return "danger";
  return "neutral";
}

export default function Logs() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [filters, setFilters] = useState({ alias: "", provider: "", status: "" });
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);

  const load = async (off = 0, f = filters) => {
    setLoading(true);
    try {
      const params = { limit: PAGE_SIZE, offset: off };
      if (f.alias) params.alias = f.alias;
      if (f.provider) params.provider = f.provider;
      if (f.status) params.status_code = parseInt(f.status, 10);
      const { data } = await adminClient.get("/admin/logs", { params });
      setItems(data.items);
      setTotal(data.total);
      setOffset(off);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(0, filters);
  }, []);

  const apply = (e) => {
    e?.preventDefault?.();
    load(0, filters);
  };

  const clear = () => {
    const empty = { alias: "", provider: "", status: "" };
    setFilters(empty);
    load(0, empty);
  };

  return (
    <div data-testid="logs-page">
      <PageHeader
        eyebrow="Request Logs"
        title="Every call, recorded"
        subtitle="Each /v1/chat/completions request is stored with a masked key id, resolved provider, latency, and token usage. Raw keys never touch the log."
        actions={
          <button
            onClick={() => load(offset, filters)}
            className="gw-btn-outline"
            data-testid="logs-refresh"
          >
            Refresh
          </button>
        }
      />

      <div className="px-10 py-8 max-w-[1200px]">
        <form
          onSubmit={apply}
          className="gw-card p-4 flex flex-wrap gap-3 items-end mb-6"
          data-testid="logs-filters"
        >
          <div className="flex-1 min-w-[140px]">
            <label
              className="block font-mono text-[10px] mb-1"
              style={{
                color: "var(--ash)",
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              Alias
            </label>
            <input
              className="gw-input font-mono"
              placeholder="coding-fast"
              value={filters.alias}
              onChange={(e) =>
                setFilters((p) => ({ ...p, alias: e.target.value }))
              }
              data-testid="filter-alias"
            />
          </div>
          <div className="flex-1 min-w-[140px]">
            <label
              className="block font-mono text-[10px] mb-1"
              style={{
                color: "var(--ash)",
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              Provider
            </label>
            <input
              className="gw-input font-mono"
              placeholder="openrouter"
              value={filters.provider}
              onChange={(e) =>
                setFilters((p) => ({ ...p, provider: e.target.value }))
              }
              data-testid="filter-provider"
            />
          </div>
          <div className="w-[120px]">
            <label
              className="block font-mono text-[10px] mb-1"
              style={{
                color: "var(--ash)",
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              Status
            </label>
            <input
              className="gw-input font-mono"
              placeholder="200"
              value={filters.status}
              onChange={(e) =>
                setFilters((p) => ({ ...p, status: e.target.value }))
              }
              data-testid="filter-status"
            />
          </div>
          <button
            type="submit"
            className="gw-btn-primary"
            data-testid="filter-apply"
          >
            Apply
          </button>
          <button
            type="button"
            onClick={clear}
            className="gw-btn-ghost"
            data-testid="filter-clear"
          >
            Clear
          </button>
        </form>

        <div className="gw-card overflow-hidden" data-testid="logs-table">
          <div
            className="px-5 py-3 flex items-center justify-between font-mono text-[11px]"
            style={{
              borderBottom: "1px solid var(--hairline-strong)",
              color: "var(--ash)",
            }}
          >
            <span data-testid="logs-total">{total} total</span>
            <span>
              showing {items.length ? offset + 1 : 0}–{offset + items.length}
            </span>
          </div>
          <table className="w-full text-[13px]">
            <thead>
              <tr
                style={{
                  borderBottom: "1px solid var(--hairline)",
                  color: "var(--ash)",
                }}
              >
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Time
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Alias
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Provider
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Status
                </th>
                <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Latency
                </th>
                <th className="text-right px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Tokens
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Fallback
                </th>
              </tr>
            </thead>
            <tbody>
              {!loading && items.length === 0 && (
                <tr>
                  <td
                    colSpan={7}
                    className="px-5 py-10 text-center font-mono text-[13px]"
                    style={{ color: "var(--ash)" }}
                  >
                    No logs match these filters.
                  </td>
                </tr>
              )}
              {items.map((it) => (
                <tr
                  key={it.id}
                  onClick={() => setSelected(it)}
                  className="cursor-pointer"
                  style={{
                    borderTop: "1px solid var(--hairline)",
                    color: "var(--body)",
                  }}
                  data-testid={`log-row-${it.id}`}
                >
                  <td className="px-5 py-3 font-mono text-[12px]">
                    {formatTime(it.timestamp)}
                  </td>
                  <td className="px-5 py-3 font-mono">{it.requested_model_alias}</td>
                  <td className="px-5 py-3 font-mono">
                    {it.resolved_provider}
                    <span style={{ color: "var(--ash)" }}>
                      {" "}
                      / {it.resolved_provider_model}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <Pill variant={statusVariant(it.status_code)}>
                      {it.status_code}
                    </Pill>
                  </td>
                  <td className="px-5 py-3 text-right font-mono">
                    {formatMs(it.latency_ms)}
                  </td>
                  <td className="px-5 py-3 text-right font-mono">
                    {it.total_tokens || 0}
                  </td>
                  <td className="px-5 py-3">
                    {it.fallback_used ? (
                      <Pill variant="warn">→ {it.fallback_provider}</Pill>
                    ) : (
                      <span style={{ color: "var(--stone)" }}>—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* pagination */}
          <div
            className="px-5 py-3 flex items-center justify-between"
            style={{ borderTop: "1px solid var(--hairline)" }}
          >
            <button
              onClick={() => load(Math.max(0, offset - PAGE_SIZE), filters)}
              disabled={offset === 0}
              className="gw-btn-outline"
              data-testid="logs-prev"
            >
              ← Previous
            </button>
            <span
              className="font-mono text-[11px]"
              style={{ color: "var(--ash)" }}
            >
              {Math.floor(offset / PAGE_SIZE) + 1} /{" "}
              {Math.max(1, Math.ceil(total / PAGE_SIZE))}
            </span>
            <button
              onClick={() => load(offset + PAGE_SIZE, filters)}
              disabled={offset + PAGE_SIZE >= total}
              className="gw-btn-outline"
              data-testid="logs-next"
            >
              Next →
            </button>
          </div>
        </div>
      </div>

      {/* detail drawer */}
      {selected && (
        <div
          className="fixed inset-0 z-50 flex justify-end"
          style={{ background: "rgba(0,0,0,0.6)" }}
          onClick={() => setSelected(null)}
          data-testid="log-detail-overlay"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="h-full w-[520px] overflow-y-auto"
            style={{
              background: "var(--surface-card)",
              borderLeft: "1px solid var(--hairline-strong)",
            }}
          >
            <div
              className="px-6 py-5 flex items-center justify-between"
              style={{ borderBottom: "1px solid var(--hairline-strong)" }}
            >
              <div>
                <div
                  className="font-mono text-[11px] mb-1"
                  style={{ color: "var(--ash)", letterSpacing: "0.06em" }}
                >
                  REQUEST · {selected.id?.slice(0, 8)}
                </div>
                <div className="serif" style={{ fontSize: "22px" }}>
                  Log detail
                </div>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="gw-btn-outline"
                data-testid="log-detail-close"
              >
                Close
              </button>
            </div>
            <pre
              className="font-mono text-[12px] px-6 py-5 whitespace-pre-wrap break-all"
              style={{ color: "var(--body)" }}
              data-testid="log-detail-json"
            >
              {JSON.stringify(selected, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
}
