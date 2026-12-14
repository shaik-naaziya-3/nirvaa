import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Lock, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import type { UserRole } from "../types/nirvaa";

export const AuthPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register">(initialMode);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [homeCity, setHomeCity] = useState("Bengaluru");
  const [role, setRole] = useState<UserRole>("both");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          phone_number: phone || undefined,
          home_city: homeCity || undefined,
          role,
        });
      }
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#050B18] px-4 py-10 flex flex-col items-center justify-center">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-32 left-1/2 h-96 w-96 -translate-x-1/2 rounded-full bg-[#16D9D2]/10 blur-[120px]"
      />

      <div className="relative z-10 w-full max-w-md space-y-6 nirvaa-page-enter">
        <div className="flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-[#16D9D2]">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to NIRVAA
          </Link>
          <span className="inline-flex items-center gap-1 text-[11px] text-[#8875FF]">
            <Lock className="h-3 w-3" /> Argon2 + JWT Secured
          </span>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-[#16D9D2] to-[#8875FF] shadow-lg shadow-[#16D9D2]/15">
            <ShieldCheck className="h-6 w-6 text-[#050B18]" />
          </div>
          <div>
            <div className="text-lg font-bold tracking-[0.14em] text-white">NIRVAA</div>
            <div className="text-xs text-slate-400">Your Journey. Your Privacy. Your Safety.</div>
          </div>
        </div>

        <div className="nirvaa-card rounded-2xl p-6 sm:p-7">
          <div className="grid grid-cols-2 gap-1.5 rounded-xl border border-slate-800 bg-[#050B18] p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`rounded-lg py-2 text-xs font-bold transition ${
                mode === "login"
                  ? "bg-[#16D9D2] text-[#050B18] shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`rounded-lg py-2 text-xs font-bold transition ${
                mode === "register"
                  ? "bg-[#16D9D2] text-[#050B18] shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium text-slate-300">Full Name</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarohi Sharma"
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300">Password</label>
              <input
                type="password"
                required
                minLength={mode === "register" ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === "register" ? "Minimum 8 characters" : "Enter password"}
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>

            {mode === "register" && (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300">
                      Phone (Optional)
                    </label>
                    <input
                      type="text"
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      placeholder="+91-98..."
                      className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300">Home City</label>
                    <input
                      type="text"
                      value={homeCity}
                      onChange={(e) => setHomeCity(e.target.value)}
                      className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-300">
                    Primary Usage Role
                  </label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value as UserRole)}
                    className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
                  >
                    <option value="both">Passenger &amp; Trusted Contact</option>
                    <option value="passenger">Passenger Only</option>
                    <option value="trusted_contact">Trusted Contact Only</option>
                  </select>
                </div>
              </>
            )}

            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-3.5 py-2.5 text-xs text-rose-200">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-[#16D9D2] py-2.5 text-sm font-bold text-[#050B18] shadow-lg shadow-[#16D9D2]/15 transition hover:brightness-110 disabled:opacity-50"
            >
              {submitting
                ? "Authenticating..."
                : mode === "login"
                ? "Sign In to NIRVAA"
                : "Create NIRVAA Account"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
