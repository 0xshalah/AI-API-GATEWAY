import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";

export default function Aliases() {
  const [aliases, setAliases] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await adminClient.get("/admin/aliases");
        setAliases(data.aliases || []);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <div data-testid="aliases-page">
      <PageHeader
        eyebrow="Model Aliases"
        title="Routing table"
        subtitle="Clients call aliases like coding-fast or reasoning. The gateway resolves them to a provider and a model. Each alias also carries a fallback for resilience."
      />

      <div className="px-10 py-8 max-w-[1200px]">
        {loading && (
          <div className="font-mono text-[13px]" style={{ color: "var(--ash)" }}>
            Loading…
          </div>
        )}
        <div className="gw-card overflow-hidden" data-testid="alias-table">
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
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Primary
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Fallback
                </th>
                <th className="text-left px-5 py-3 font-mono text-[11px] uppercase tracking-wider">
                  Status
                </th>
              </tr>
            </thead>
            <tbody>
              {aliases.map((a) => (
                <tr
                  key={a.alias}
                  style={{
                    borderTop: "1px solid var(--hairline)",
                    color: "var(--body)",
                  }}
                  data-testid={`alias-row-${a.alias}`}
                >
                  <td className="px-5 py-4 align-top">
                    <div>
                      <Pill variant="neutral">{a.alias}</Pill>
                    </div>
                    {a.description && (
                      <div
                        className="mt-2 text-[12px]"
                        style={{ color: "var(--charcoal)" }}
                      >
                        {a.description}
                      </div>
                    )}
                  </td>
                  <td className="px-5 py-4 align-top font-mono text-[12px]">
                    <div style={{ color: "var(--ink)" }}>{a.provider}</div>
                    <div style={{ color: "var(--ash)" }}>{a.provider_model}</div>
                  </td>
                  <td className="px-5 py-4 align-top font-mono text-[12px]">
                    {a.fallback_provider ? (
                      <>
                        <div style={{ color: "var(--ink)" }}>
                          {a.fallback_provider}
                        </div>
                        <div style={{ color: "var(--ash)" }}>
                          {a.fallback_model}
                        </div>
                      </>
                    ) : (
                      <span style={{ color: "var(--stone)" }}>—</span>
                    )}
                  </td>
                  <td className="px-5 py-4 align-top">
                    <Pill variant={a.enabled ? "success" : "muted"} dot>
                      {a.enabled ? "Enabled" : "Disabled"}
                    </Pill>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p
          className="mt-5 text-[12px] font-mono"
          style={{ color: "var(--ash)" }}
        >
          Mappings are seeded from backend/aliases.py and persisted in MongoDB.
          Editing aliases from the UI is on the P2 roadmap.
        </p>
      </div>
    </div>
  );
}
