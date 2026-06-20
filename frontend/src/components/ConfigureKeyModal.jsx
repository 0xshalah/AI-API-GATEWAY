import React, { useEffect, useRef, useState } from "react";
import { Eye, EyeOff, X } from "lucide-react";
import { adminClient, formatErr } from "@/lib/api";

export default function ConfigureKeyModal({ provider, onClose, onSaved }) {
  const [apiKey, setApiKey] = useState("");
  const [show, setShow] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [error, setError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
    const onEsc = (e) => e.key === "Escape" && onClose?.();
    window.addEventListener("keydown", onEsc);
    return () => window.removeEventListener("keydown", onEsc);
  }, [onClose]);

  const save = async (e) => {
    e?.preventDefault?.();
    setError("");
    setTestResult(null);
    setSaving(true);
    try {
      await adminClient.post(
        `/admin/provider-secrets/${provider.id}`,
        { api_key: apiKey.trim() }
      );
      setApiKey(""); // clear immediately
      onSaved?.();
      onClose?.();
    } catch (err) {
      setError(formatErr(err));
    } finally {
      setSaving(false);
    }
  };

  const remove = async () => {
    setError("");
    setDeleting(true);
    try {
      await adminClient.delete(`/admin/provider-secrets/${provider.id}`);
      onSaved?.();
      onClose?.();
    } catch (err) {
      setError(formatErr(err));
    } finally {
      setDeleting(false);
    }
  };

  const runTest = async () => {
    setError("");
    setTestResult(null);
    setTesting(true);
    try {
      const { data } = await adminClient.post(
        `/admin/provider-secrets/${provider.id}/test`
      );
      setTestResult(data);
      onSaved?.();
    } catch (err) {
      setError(formatErr(err));
    } finally {
      setTesting(false);
    }
  };

  const encryptionAvailable = provider.encryption_available !== false;
  const hasStoredKey =
    provider.configured && (provider.source === "db" || provider.source === "env");

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center px-4"
      style={{ background: "rgba(0,0,0,0.6)" }}
      onClick={onClose}
      data-testid="configure-key-modal"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="gw-card-elevated relative w-full max-w-[520px] p-7"
        style={{ background: "var(--surface-elevated)" }}
      >
        <button
          onClick={onClose}
          className="absolute top-4 right-4"
          style={{ color: "var(--ash)" }}
          aria-label="close"
          data-testid="configure-key-close"
        >
          <X size={18} />
        </button>

        <div
          className="font-mono text-[11px] mb-1"
          style={{
            color: "var(--ash)",
            letterSpacing: "0.06em",
            textTransform: "uppercase",
          }}
        >
          {provider.adapter}
        </div>
        <h2
          className="serif"
          style={{ color: "var(--ink)", fontSize: "30px", lineHeight: 1.05 }}
        >
          Configure {provider.name}
        </h2>
        <p
          className="mt-2 text-[13px]"
          style={{ color: "var(--charcoal)" }}
        >
          Stored encrypted in MongoDB. Overrides{" "}
          <span className="font-mono" style={{ color: "var(--ink)" }}>
            {provider.env_var}
          </span>{" "}
          when set.
        </p>

        {!encryptionAvailable && (
          <div
            className="mt-5 p-3 rounded-[8px] font-mono text-[12px]"
            style={{
              background: "rgba(255,197,61,0.08)",
              border: "1px solid rgba(255,197,61,0.3)",
              color: "var(--accent-yellow)",
            }}
            data-testid="encryption-warning"
          >
            ⚠ KEY_ENCRYPTION_SECRET is not set in backend/.env. Saving keys
            from the dashboard is disabled until this is configured and the
            backend is restarted.
          </div>
        )}

        {hasStoredKey && (
          <div
            className="mt-5 p-3 rounded-[8px]"
            style={{
              background: "var(--surface-deep)",
              border: "1px solid var(--hairline)",
            }}
          >
            <div className="flex items-center justify-between">
              <span
                className="font-mono text-[11px]"
                style={{
                  color: "var(--ash)",
                  letterSpacing: "0.06em",
                  textTransform: "uppercase",
                }}
              >
                Current key · {provider.source}
              </span>
              {provider.last_updated && (
                <span
                  className="font-mono text-[11px]"
                  style={{ color: "var(--ash)" }}
                >
                  updated {new Date(provider.last_updated).toLocaleString()}
                </span>
              )}
            </div>
            <div
              className="font-mono text-[14px] mt-2"
              style={{ color: "var(--ink)" }}
              data-testid="current-masked-key"
            >
              {provider.masked_key || "(present)"}
            </div>
          </div>
        )}

        <form onSubmit={save} className="mt-6">
          <label
            className="block mb-2 font-mono text-[11px]"
            style={{
              color: "var(--charcoal)",
              letterSpacing: "0.06em",
              textTransform: "uppercase",
            }}
          >
            {hasStoredKey ? "Replace key" : "API key"}
          </label>
          <div className="relative">
            <input
              ref={inputRef}
              type={show ? "text" : "password"}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              className="gw-input font-mono pr-12"
              placeholder={`Paste ${provider.name} API key`}
              disabled={!encryptionAvailable}
              autoComplete="off"
              spellCheck={false}
              data-testid="configure-key-input"
            />
            <button
              type="button"
              onClick={() => setShow((v) => !v)}
              className="absolute right-3 top-1/2 -translate-y-1/2"
              style={{ color: "var(--ash)" }}
              aria-label={show ? "hide" : "show"}
              data-testid="configure-key-toggle-visibility"
            >
              {show ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>

          {testResult && (
            <div
              className="mt-4 p-3 rounded-[8px] font-mono text-[12px]"
              style={{
                background: testResult.ok
                  ? "rgba(17,255,153,0.06)"
                  : "rgba(255,32,71,0.08)",
                border: `1px solid ${
                  testResult.ok
                    ? "rgba(17,255,153,0.3)"
                    : "rgba(255,32,71,0.3)"
                }`,
                color: testResult.ok
                  ? "var(--accent-green)"
                  : "var(--accent-red)",
              }}
              data-testid="configure-key-test-result"
            >
              {testResult.ok ? "✓" : "✕"} {testResult.message}
            </div>
          )}

          {error && (
            <div
              className="mt-4 p-3 rounded-[8px] font-mono text-[12px]"
              style={{
                background: "rgba(255,32,71,0.08)",
                border: "1px solid rgba(255,32,71,0.3)",
                color: "var(--accent-red)",
              }}
              data-testid="configure-key-error"
            >
              {error}
            </div>
          )}

          <div className="mt-6 flex items-center gap-2">
            <button
              type="submit"
              disabled={!apiKey.trim() || saving || !encryptionAvailable}
              className="gw-btn-primary"
              data-testid="configure-key-save"
            >
              {saving ? "Saving…" : "Save key"}
            </button>
            <button
              type="button"
              disabled={!hasStoredKey || testing}
              onClick={runTest}
              className="gw-btn-ghost"
              data-testid="configure-key-test"
            >
              {testing ? "Testing…" : "Test connection"}
            </button>

            <div className="flex-1" />

            {hasStoredKey && (
              <>
                {!confirmDelete ? (
                  <button
                    type="button"
                    onClick={() => setConfirmDelete(true)}
                    className="gw-btn-outline"
                    style={{ color: "var(--accent-red)" }}
                    data-testid="configure-key-delete"
                  >
                    Delete
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={remove}
                    disabled={deleting}
                    className="gw-btn-outline"
                    style={{
                      color: "var(--accent-red)",
                      borderColor: "rgba(255,32,71,0.4)",
                    }}
                    data-testid="configure-key-delete-confirm"
                  >
                    {deleting ? "Deleting…" : "Confirm delete"}
                  </button>
                )}
              </>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
