import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";
import ConfigureKeyModal from "@/components/ConfigureKeyModal";
import { formatTime } from "@/lib/format";

export default function Providers() {
  const [providers, setProviders] = useState([]);
  const [encryptionAvailable, setEncryptionAvailable] = useState(true);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await adminClient.get("/admin/providers");
      setProviders(data.providers || []);
      setEncryptionAvailable(data.encryption_available !== false);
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
        subtitle="Configure each provider's API key from the dashboard or backend/.env. Dashboard-stored keys are encrypted at rest and override .env values."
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
        {!encryptionAvailable && (
          <div
            className="gw-card p-4 mb-6 flex items-center gap-3"
            style={{
              borderColor: "rgba(255,197,61,0.3)",
              background: "rgba(255,197,61,0.04)",
            }}
            data-testid="encryption-banner"
          >
            <Pill variant="warn" dot>
              warning
            </Pill>
            <div className="text-[13px]" style={{ color: "var(--body)" }}>
              <span className="font-mono" style={{ color: "var(--ink)" }}>
                KEY_ENCRYPTION_SECRET
              </span>{" "}
              is not set in <span className="font-mono">backend/.env</span>.
              Saving provider keys from the dashboard is disabled until this
              is configured. Existing keys from{" "}
              <span className="font-mono">.env</span> still work.
            </div>
          </div>
        )}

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

              <div className="font-mono text-[12px] space-y-1.5 mb-4">
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>provider id</span>
                  <span style={{ color: "var(--body)" }}>{p.id}</span>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>env var</span>
                  <span style={{ color: "var(--body)" }}>{p.env_var}</span>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: "var(--ash)" }}>key source</span>
                  <span
                    style={{
                      color:
                        p.source === "db"
                          ? "var(--accent-green)"
                          : p.source === "env"
                            ? "var(--accent-blue)"
                            : "var(--mute)",
                    }}
                    data-testid={`provider-${p.id}-source`}
                  >
                    {p.source}
                  </span>
                </div>
                {p.masked_key && (
                  <div className="flex justify-between">
                    <span style={{ color: "var(--ash)" }}>masked key</span>
                    <span
                      style={{ color: "var(--ink)" }}
                      data-testid={`provider-${p.id}-masked`}
                    >
                      {p.masked_key}
                    </span>
                  </div>
                )}
                {p.last_updated && (
                  <div className="flex justify-between">
                    <span style={{ color: "var(--ash)" }}>last updated</span>
                    <span style={{ color: "var(--body)" }}>
                      {formatTime(p.last_updated)}
                    </span>
                  </div>
                )}
                {p.last_test && (
                  <div className="flex justify-between">
                    <span style={{ color: "var(--ash)" }}>last test</span>
                    <span
                      style={{
                        color: p.last_test.ok
                          ? "var(--accent-green)"
                          : "var(--accent-red)",
                      }}
                      data-testid={`provider-${p.id}-last-test`}
                    >
                      {p.last_test.ok ? "✓ ok" : `✕ ${p.last_test.message}`}
                    </span>
                  </div>
                )}
              </div>

              <button
                onClick={() =>
                  setSelected({ ...p, encryption_available: encryptionAvailable })
                }
                className="gw-btn-ghost w-full"
                data-testid={`provider-${p.id}-configure`}
              >
                {p.configured ? "Update key" : "Configure key"}
              </button>
            </div>
          ))}
        </div>
      </div>

      {selected && (
        <ConfigureKeyModal
          provider={selected}
          onClose={() => setSelected(null)}
          onSaved={load}
        />
      )}
    </div>
  );
}
