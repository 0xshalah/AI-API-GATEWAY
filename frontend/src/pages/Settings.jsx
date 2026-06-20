import React, { useEffect, useState } from "react";
import { adminClient } from "@/lib/api";
import PageHeader from "@/components/PageHeader";
import Pill from "@/components/Pill";

export default function Settings() {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await adminClient.get("/admin/settings");
        setSettings(data);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <div data-testid="settings-page">
      <PageHeader
        eyebrow="Settings"
        title="Configuration"
        subtitle="Read-only view of the gateway's current configuration. All secrets live in backend/.env. Restart the backend after editing .env."
      />
      <div className="px-10 py-8 max-w-[1000px]">
        {loading && (
          <div className="font-mono text-[13px]" style={{ color: "var(--ash)" }}>
            Loading…
          </div>
        )}
        {settings && (
          <>
            <section className="mb-8">
              <h2
                className="serif mb-3"
                style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
              >
                Limits
              </h2>
              <div className="gw-card overflow-hidden">
                <Row label="rate_limit_per_minute" value={settings.rate_limit_per_minute} />
                <Row
                  label="max_messages_per_request"
                  value={settings.max_messages_per_request}
                />
                <Row label="max_total_chars" value={settings.max_total_chars} />
                <Row
                  label="provider_timeout_seconds"
                  value={settings.provider_timeout_seconds}
                />
              </div>
            </section>

            <section className="mb-8">
              <h2
                className="serif mb-3"
                style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
              >
                Default gateway key
              </h2>
              <div className="gw-card p-5">
                <div className="flex items-center justify-between mb-3">
                  <span
                    className="font-mono text-[11px]"
                    style={{ color: "var(--ash)", letterSpacing: "0.06em" }}
                  >
                    MASKED
                  </span>
                  <Pill variant="success" dot>
                    active
                  </Pill>
                </div>
                <div
                  className="font-mono text-[15px]"
                  style={{ color: "var(--ink)" }}
                  data-testid="masked-key"
                >
                  {settings.default_gateway_key_masked || "—"}
                </div>
                <div
                  className="font-mono text-[11px] mt-3"
                  style={{ color: "var(--ash)" }}
                >
                  log id: {settings.default_gateway_key_id}
                </div>
                <p
                  className="text-[12px] mt-4"
                  style={{ color: "var(--charcoal)" }}
                >
                  The full key is set by{" "}
                  <span className="font-mono" style={{ color: "var(--ink)" }}>
                    DEFAULT_GATEWAY_KEY
                  </span>{" "}
                  in backend/.env and is never returned by the API.
                </p>
              </div>
            </section>

            <section className="mb-8">
              <h2
                className="serif mb-3"
                style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
              >
                Provider key encryption
              </h2>
              <div className="gw-card p-5">
                <div className="flex items-center justify-between mb-3">
                  <span
                    className="font-mono text-[11px]"
                    style={{ color: "var(--ash)", letterSpacing: "0.06em" }}
                  >
                    KEY_ENCRYPTION_SECRET
                  </span>
                  <Pill
                    variant={settings.encryption_available ? "success" : "warn"}
                    dot
                    testId="encryption-status"
                  >
                    {settings.encryption_available
                      ? "configured"
                      : "missing"}
                  </Pill>
                </div>
                <p
                  className="text-[13px]"
                  style={{ color: "var(--body)" }}
                >
                  {settings.encryption_available
                    ? "Dashboard-stored provider keys are encrypted at rest in MongoDB using a key derived from this secret. Back this value up — losing it means stored provider keys cannot be decrypted."
                    : "Not set. Provider keys can only be configured via backend/.env until this is added and the backend is restarted."}
                </p>
              </div>
            </section>

            <section>
              <h2
                className="serif mb-3"
                style={{ color: "var(--ink)", fontSize: "26px", lineHeight: 1.1 }}
              >
                Providers configured
              </h2>
              <div className="gw-card p-5">
                {settings.providers_configured.length === 0 ? (
                  <p style={{ color: "var(--body)" }}>
                    No provider keys configured. The gateway will return{" "}
                    <code className="font-mono">503 provider_error</code> on
                    chat-completion calls until a provider is configured.
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {settings.providers_configured.map((p) => (
                      <Pill key={p} variant="success" dot>
                        {p}
                      </Pill>
                    ))}
                  </div>
                )}
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
}

function Row({ label, value }) {
  return (
    <div
      className="px-5 py-3 flex items-center justify-between"
      style={{ borderBottom: "1px solid var(--hairline)" }}
    >
      <span
        className="font-mono text-[12px]"
        style={{ color: "var(--ash)" }}
      >
        {label}
      </span>
      <span
        className="font-mono text-[14px]"
        style={{ color: "var(--ink)" }}
      >
        {value}
      </span>
    </div>
  );
}
