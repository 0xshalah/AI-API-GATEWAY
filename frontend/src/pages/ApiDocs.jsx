import React from "react";
import PageHeader from "@/components/PageHeader";
import CodeWindow from "@/components/CodeWindow";
import Pill from "@/components/Pill";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "https://your-gateway.example.com";

const curlChat = `curl -X POST "${BACKEND_URL}/api/v1/chat/completions" \\
  -H "Authorization: Bearer YOUR_GATEWAY_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "coding-fast",
    "messages": [
      { "role": "user", "content": "Reply OK only." }
    ],
    "temperature": 0.2,
    "max_tokens": 20,
    "stream": false
  }'`;

const curlModels = `curl "${BACKEND_URL}/api/v1/models" \\
  -H "Authorization: Bearer YOUR_GATEWAY_KEY"`;

const sampleSuccess = `{
  "id": "chatcmpl_gw_abc123...",
  "object": "chat.completion",
  "created": 1710000000,
  "model": "coding-fast",
  "choices": [
    {
      "index": 0,
      "message": { "role": "assistant", "content": "OK" },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 12,
    "completion_tokens": 1,
    "total_tokens": 13
  }
}`;

const sampleError = `{
  "error": {
    "message": "Provider 'openrouter' is not configured.",
    "type": "provider_error",
    "code": "provider_unconfigured"
  }
}`;

const pythonOpenAI = `# OpenAI Python SDK works because we are OpenAI-compatible
from openai import OpenAI

client = OpenAI(
    base_url="${BACKEND_URL}/api/v1",
    api_key="YOUR_GATEWAY_KEY",
)

resp = client.chat.completions.create(
    model="coding-fast",
    messages=[{"role": "user", "content": "Reply OK only."}],
    max_tokens=20,
)
print(resp.choices[0].message.content)`;

export default function ApiDocs() {
  return (
    <div data-testid="docs-page">
      <PageHeader
        eyebrow="API Documentation"
        title="OpenAI-compatible. Provider-agnostic."
        subtitle="Authenticate with a gateway key, send an OpenAI-style request, and the gateway routes it to a configured provider with automatic fallback."
      />

      <div className="px-10 py-8 max-w-[1100px] space-y-12">
        {/* base */}
        <section data-testid="docs-base">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Base URL
          </h2>
          <CodeWindow
            title="base-url"
            language="text"
            testId="docs-base-url"
            code={`${BACKEND_URL}/api`}
          />
        </section>

        {/* auth */}
        <section data-testid="docs-auth">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Authentication
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            Send your gateway key in the{" "}
            <code className="font-mono">Authorization</code> header. The gateway
            verifies it in constant time; the raw key is never written to logs —
            only a hashed{" "}
            <code className="font-mono" style={{ color: "var(--ink)" }}>
              gwk_<span style={{ color: "var(--ash)" }}>xxxxxxxxxxxx</span>
            </code>{" "}
            id.
          </p>
          <CodeWindow
            title="header"
            language="text"
            testId="docs-auth-header"
            code={`Authorization: Bearer YOUR_GATEWAY_KEY`}
          />
        </section>

        {/* models */}
        <section data-testid="docs-models">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            <span className="font-mono text-[18px] text-[var(--ash)] mr-2">
              GET
            </span>
            /v1/models
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            Returns the list of model aliases this gateway exposes.
          </p>
          <CodeWindow title="curl" code={curlModels} testId="docs-models-curl" />
        </section>

        {/* chat */}
        <section data-testid="docs-chat">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            <span className="font-mono text-[18px] text-[var(--ash)] mr-2">
              POST
            </span>
            /v1/chat/completions
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            OpenAI-style chat completion. Required fields:{" "}
            <code className="font-mono">model</code>,{" "}
            <code className="font-mono">messages</code>. Optional:{" "}
            <code className="font-mono">temperature</code>,{" "}
            <code className="font-mono">max_tokens</code>,{" "}
            <code className="font-mono">stream</code>.
          </p>

          <CodeWindow title="curl" code={curlChat} testId="docs-chat-curl" />

          <div className="mt-5 grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div>
              <div
                className="font-mono text-[11px] mb-2"
                style={{ color: "var(--ash)", letterSpacing: "0.06em" }}
              >
                SUCCESS · 200
              </div>
              <CodeWindow
                title="response.json"
                language="json"
                code={sampleSuccess}
                testId="docs-chat-success"
              />
            </div>
            <div>
              <div
                className="font-mono text-[11px] mb-2"
                style={{ color: "var(--ash)", letterSpacing: "0.06em" }}
              >
                ERROR · 503
              </div>
              <CodeWindow
                title="response.json"
                language="json"
                code={sampleError}
                testId="docs-chat-error"
              />
            </div>
          </div>
        </section>

        {/* python sdk */}
        <section data-testid="docs-python">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Use the OpenAI SDK
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            Because the gateway speaks OpenAI&apos;s wire format, any SDK that lets
            you set a base URL will just work.
          </p>
          <CodeWindow
            title="example.py"
            language="python"
            code={pythonOpenAI}
            testId="docs-python-curl"
          />
        </section>

        {/* provider keys */}
        <section data-testid="docs-provider-keys">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Configuring provider keys
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            There are two ways to give the gateway a provider API key. The
            resolution order is dashboard-stored first, then{" "}
            <code className="font-mono">.env</code>.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="gw-card p-5">
              <div
                className="font-mono text-[11px] mb-2"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Option 1 · Dashboard
              </div>
              <p style={{ color: "var(--body)" }} className="text-[13px]">
                Open <span className="font-mono">Providers</span>, click{" "}
                <span className="font-mono">Configure key</span>, paste the
                API key. The gateway encrypts and stores it in MongoDB using{" "}
                <span className="font-mono">KEY_ENCRYPTION_SECRET</span>.
                Overrides any matching{" "}
                <span className="font-mono">.env</span> value.
              </p>
            </div>
            <div className="gw-card p-5">
              <div
                className="font-mono text-[11px] mb-2"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Option 2 · backend/.env
              </div>
              <p style={{ color: "var(--body)" }} className="text-[13px]">
                Set <span className="font-mono">OPENROUTER_API_KEY</span>{" "}
                (and friends) in <span className="font-mono">backend/.env</span>{" "}
                and restart. Used as the fallback when no dashboard key is set.
              </p>
            </div>
          </div>
          <div
            className="gw-card p-4 mt-4 font-mono text-[12px]"
            style={{
              borderColor: "rgba(255,197,61,0.3)",
              background: "rgba(255,197,61,0.04)",
              color: "var(--accent-yellow)",
            }}
          >
            ⚠ Back up{" "}
            <span style={{ color: "var(--ink)" }}>KEY_ENCRYPTION_SECRET</span>.
            If lost, dashboard-stored provider keys cannot be decrypted and you
            will need to re-enter them.
          </div>
        </section>

        {/* streaming */}
        <section data-testid="docs-streaming">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Streaming (MVP limitation)
          </h2>
          <div className="gw-card p-5 flex items-start gap-4">
            <Pill variant="warn" dot>
              MVP
            </Pill>
            <p style={{ color: "var(--body)" }}>
              The endpoint accepts{" "}
              <code className="font-mono">stream: true</code>, but true
              server-sent events are not yet implemented. The gateway logs the
              request and safely returns a complete non-streaming response. True
              SSE streaming is on the P2 roadmap.
            </p>
          </div>
        </section>

        {/* rate / size */}
        <section data-testid="docs-limits">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Limits
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="gw-card p-5">
              <div
                className="font-mono text-[11px]"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Rate limit
              </div>
              <div
                className="font-mono mt-2"
                style={{ color: "var(--ink)", fontSize: "20px" }}
              >
                60 req/min
              </div>
              <p
                className="text-[12px] mt-2"
                style={{ color: "var(--charcoal)" }}
              >
                Per gateway key. Exceeded → HTTP 429.
              </p>
            </div>
            <div className="gw-card p-5">
              <div
                className="font-mono text-[11px]"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Max messages
              </div>
              <div
                className="font-mono mt-2"
                style={{ color: "var(--ink)", fontSize: "20px" }}
              >
                64
              </div>
              <p
                className="text-[12px] mt-2"
                style={{ color: "var(--charcoal)" }}
              >
                Per request. Exceeded → HTTP 413.
              </p>
            </div>
            <div className="gw-card p-5">
              <div
                className="font-mono text-[11px]"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Total chars
              </div>
              <div
                className="font-mono mt-2"
                style={{ color: "var(--ink)", fontSize: "20px" }}
              >
                24,000
              </div>
              <p
                className="text-[12px] mt-2"
                style={{ color: "var(--charcoal)" }}
              >
                Across all message content.
              </p>
            </div>
          </div>
        </section>

        {/* errors */}
        <section data-testid="docs-errors">
          <h2
            className="serif mb-3"
            style={{ color: "var(--ink)", fontSize: "28px", lineHeight: 1.1 }}
          >
            Error shape
          </h2>
          <p className="mb-4" style={{ color: "var(--body)" }}>
            Every error is JSON. External provider failures use HTTP{" "}
            <code className="font-mono">503</code> (not 502) to avoid ingress
            wrapping the body in HTML.
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-4">
            {[
              "authentication_error",
              "rate_limit_error",
              "invalid_request_error",
              "provider_error",
              "internal_server_error",
            ].map((t) => (
              <div key={t} className="gw-card p-4 flex items-center gap-3">
                <Pill variant="neutral">{t}</Pill>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
