import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Activity } from "lucide-react";
import { adminLogin, formatErr, getAdminToken, setAdminToken } from "@/lib/api";

export default function LoginPage() {
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (getAdminToken()) navigate("/", { replace: true });
  }, [navigate]);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await adminLogin(password);
      setAdminToken(data.access_token);
      navigate("/", { replace: true });
    } catch (err) {
      setError(formatErr(err) || "Invalid password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="min-h-screen flex items-center justify-center px-6 relative overflow-hidden"
      style={{ background: "var(--canvas)" }}
      data-testid="login-page"
    >
      {/* atmospheric glow */}
      <div
        aria-hidden
        className="absolute inset-x-0 top-[-180px] h-[460px] pointer-events-none"
        style={{
          background:
            "radial-gradient(ellipse at top, rgba(0,117,255,0.22), transparent 65%)",
        }}
      />

      <div className="relative w-full max-w-[420px]">
        <div className="flex items-center gap-2 mb-8 justify-center">
          <Activity size={18} style={{ color: "var(--ink)" }} />
          <span
            className="font-mono text-[11px]"
            style={{ color: "var(--ash)", letterSpacing: "0.08em" }}
          >
            AI · API · GATEWAY
          </span>
        </div>

        <h1
          className="serif text-center"
          style={{
            color: "var(--ink)",
            fontSize: "52px",
            lineHeight: 1.0,
            letterSpacing: "-0.02em",
          }}
        >
          Sign in
        </h1>
        <p
          className="text-center mt-3 mb-10"
          style={{ color: "var(--body)", fontSize: "15px" }}
        >
          Admin console for the AI API Gateway.
        </p>

        <form onSubmit={submit} className="gw-card p-7" data-testid="login-form">
          <label
            className="block mb-2 font-mono text-[11px]"
            style={{
              color: "var(--charcoal)",
              letterSpacing: "0.06em",
              textTransform: "uppercase",
            }}
          >
            Admin password
          </label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="gw-input font-mono"
            placeholder="••••••••••••••••"
            autoFocus
            required
            data-testid="login-password-input"
          />

          {error && (
            <div
              className="mt-4 p-3 rounded-[8px] text-[13px] font-mono"
              style={{
                background: "rgba(255,32,71,0.08)",
                border: "1px solid rgba(255,32,71,0.3)",
                color: "var(--accent-red)",
              }}
              data-testid="login-error"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !password}
            className="gw-btn-primary w-full mt-6"
            data-testid="login-submit"
          >
            {loading ? "Signing in…" : "Continue"}
          </button>

          <p
            className="text-center mt-5 font-mono text-[11px]"
            style={{ color: "var(--ash)" }}
          >
            password lives in backend/.env · ADMIN_PASSWORD
          </p>
        </form>
      </div>
    </div>
  );
}
