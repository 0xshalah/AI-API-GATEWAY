import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";

export default function Providers() {
  const [providers, setProviders] = useState([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await adminClient.get("/admin/providers");
      setProviders(data.providers || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div data-testid="providers-page">
      <PageHeader
        eyebrow="Providers"
        title="Provider status"
        subtitle="Each provider's API key lives only in backend/.env. Add a key and restart the backend to flip a provider from unconfigured to configured."
        actions={
          <button
            onClick={load}
            className="gw-btn-outline"
            data-testid="providers-refresh"
          >
            Refresh
          </button>
        }
      />

      <div className="px-10 py-8 max-w-[1200px]">
        {loading && (
          <div className="font-mono text-[13px]" style={{ color: "var(--ash)" }}>
            Loading…
          </div>
        )}
        <div
          className="grid grid-cols-1 md:grid-cols-2 gap-4"
          data-testid="provider-grid"
        >
          {providers.map((p) => (
            <div
              key={p.id}
              className="gw-card p-6"
              data-testid={`provider-${p.id}`}
            >
              <div className="flex items-start justify-between mb-4">
                <div>
                  <div
                    className="font-mono text-[11px] mb-1"
                    style={{
                      color: "var(--ash)",
                      letterSpacing: "0.06em",
                      textTransform: "uppercase",
                    }}
                  >
                    {p.adapter}
                  </div>
                  <div
                    className="serif"
                    style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
                  >
                    {p.name}
                  </div>
                </div>
                <div className="flex flex-col items-end gap-2">
                  <Pill
                    variant={p.configured ? "success" : "muted"}
                    dot
                    testId={`provider-${p.id}-configured`}
                  >
                    {p.configured ? "Configured" : "Unconfigured"}
                  </Pill>
                  <Pill
                    variant={p.active ? "success" : "muted"}
                    testId={`provider-${p.id}-active`}
                  >
                    {p.active ? "Active" : "Inactive"}
                  </Pill>
                </div>
              </div>

              <div className="font-mono text-[12px] space-y-1.5">
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>provider id</span>
                  <span style={{ color: "var(--body)" }}>{p.id}</span>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>env var</span>
                  <span style={{ color: "var(--body)" }}>{p.env_var}</span>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>key status</span>
                  <span
                    style={{
                      color: p.configured
                        ? "var(--accent-green)"
                        : "var(--mute)",
                    }}
                  >
                    {p.configured ? "present" : "blank"}
                  </span>
                </div>
              </div>

              {!p.configured && (
                <div
                  className="mt-4 p-3 rounded-[8px] font-mono text-[11px]"
                  style={{
                    background: "var(--surface-deep)",
                    border: "1px solid var(--hairline)",
                    color: "var(--charcoal)",
                  }}
                >
                  Add{" "}
                  <span style={{ color: "var(--ink)" }}>{p.env_var}=...</span> to{" "}
                  <span style={{ color: "var(--ink)" }}>backend/.env</span> then
                  restart the backend.
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
