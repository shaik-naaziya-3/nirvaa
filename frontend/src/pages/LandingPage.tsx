import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Compass,
  Cpu,
  EyeOff,
  KeyRound,
  Lock,
  MapPin,
  Radio,
  ShieldAlert,
  ShieldCheck,
  Users,
  WifiOff,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const CAPABILITIES = [
  {
    icon: Compass,
    title: "Multi-Stage Journey State Machine",
    desc: "Structured TRAVEL → ARRIVAL → MEETUP → RETURN → COMPLETED progression with stage-level confirmations and audit transitions.",
    accent: "text-[#16D9D2] bg-[#16D9D2]/10 border-[#16D9D2]/20",
  },
  {
    icon: Lock,
    title: "State-Scoped Privacy Enforcement",
    desc: "Backend-enforced disclosure across NORMAL, WARNING, EMERGENCY, and COMPLETED states with HMAC-hashed expiring share links.",
    accent: "text-[#8875FF] bg-[#8875FF]/10 border-[#8875FF]/25",
  },
  {
    icon: Activity,
    title: "Hybrid Rule + Random Forest AI",
    desc: "Deterministic safety rules paired with Scikit-learn Random Forest inference. Unreliable GPS reduces confidence instead of faking danger.",
    accent: "text-[#16D9D2] bg-[#16D9D2]/10 border-[#16D9D2]/20",
  },
  {
    icon: ShieldAlert,
    title: "ML-Independent Emergency Path",
    desc: "Manual SOS and Discreet Distress operate independently of AI scoring and remain fully functional even if the ML model is unavailable.",
    accent: "text-rose-400 bg-rose-500/10 border-rose-500/25",
  },
  {
    icon: Users,
    title: "Consent-Based Trusted Contacts",
    desc: "Explicit invitations, acceptance, and instant revocation. Guardians receive only the coordinates and risk state authorized by your policy.",
    accent: "text-[#8875FF] bg-[#8875FF]/10 border-[#8875FF]/25",
  },
  {
    icon: WifiOff,
    title: "Offline Queue & Idempotent Sync",
    desc: "Queues telemetry, check-ins, and SOS offline with original timestamps and UUIDs, syncing with exponential backoff upon reconnect.",
    accent: "text-amber-300 bg-amber-500/10 border-amber-500/25",
  },
];

const JOURNEY_STAGES = [
  {
    step: "01",
    stage: "TRAVEL",
    title: "Departure & Route Corridor",
    desc: "Session starts along your planned OpenStreetMap corridor while rule and ML engines monitor route deviation and unexpected stops.",
  },
  {
    step: "02",
    stage: "ARRIVAL",
    title: "Destination Check-In",
    desc: "Confirm safe arrival at your destination checkpoint to reset timers and prevent missed check-in escalations.",
  },
  {
    step: "03",
    stage: "MEETUP",
    title: "Stationary Dwell Awareness",
    desc: "Dwell rules adapt to the MEETUP stage so normal stationary meetings are not misclassified as transit stops.",
  },
  {
    step: "04",
    stage: "RETURN",
    title: "Return Transit Protection",
    desc: "Re-engages transit corridor monitoring and periodic check-ins for the trip back.",
  },
  {
    step: "05",
    stage: "COMPLETED",
    title: "Zero-Tail Privacy Closure",
    desc: "Transitions sharing to COMPLETED policy (NONE or STATUS_ONLY) with optional automatic GPS coordinate purge.",
  },
];

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#050B18] text-slate-100">
      {/* Subtle Animated Background with Abstract Route Lines & Gradient Lighting */}
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -top-40 left-1/4 h-[34rem] w-[34rem] rounded-full bg-[#16D9D2]/[0.07] blur-[120px]" />
        <div className="absolute top-1/3 -right-24 h-[30rem] w-[30rem] rounded-full bg-[#8875FF]/[0.08] blur-[130px]" />
        <svg
          className="absolute inset-0 h-full w-full opacity-[0.16]"
          viewBox="0 0 1440 900"
          fill="none"
          preserveAspectRatio="xMidYMid slice"
        >
          <path
            d="M-60 680 C 240 520, 480 760, 780 540 C 1020 360, 1220 460, 1520 220"
            stroke="url(#nirvaaBgRoute1)"
            strokeWidth="1.5"
            className="nirvaa-route-flow"
          />
          <path
            d="M-80 260 C 260 390, 520 140, 860 320 C 1140 470, 1320 260, 1540 340"
            stroke="url(#nirvaaBgRoute2)"
            strokeWidth="1.2"
            strokeDasharray="6 10"
          />
          <defs>
            <linearGradient id="nirvaaBgRoute1" x1="0" y1="0" x2="1440" y2="900" gradientUnits="userSpaceOnUse">
              <stop stopColor="#16D9D2" stopOpacity="0.1" />
              <stop offset="0.5" stopColor="#16D9D2" stopOpacity="0.8" />
              <stop offset="1" stopColor="#8875FF" stopOpacity="0.2" />
            </linearGradient>
            <linearGradient id="nirvaaBgRoute2" x1="0" y1="200" x2="1440" y2="500" gradientUnits="userSpaceOnUse">
              <stop stopColor="#8875FF" stopOpacity="0.1" />
              <stop offset="0.5" stopColor="#8875FF" stopOpacity="0.65" />
              <stop offset="1" stopColor="#16D9D2" stopOpacity="0.1" />
            </linearGradient>
          </defs>
        </svg>
      </div>

      {/* Header */}
      <header className="relative z-20 border-b border-slate-800/70 bg-[#050B18]/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#16D9D2] to-[#8875FF] shadow-md shadow-[#16D9D2]/20">
              <ShieldCheck className="h-5 w-5 text-[#050B18]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-base font-bold tracking-[0.16em] text-white">NIRVAA</span>
                <span className="rounded-full border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-2 py-0.5 text-[10px] font-semibold text-[#16D9D2]">
                  v1.0
                </span>
              </div>
              <div className="text-[11px] text-slate-400">Your Journey. Your Privacy. Your Safety.</div>
            </div>
          </div>

          <div className="hidden items-center gap-7 text-xs font-medium text-slate-300 md:flex">
            <a href="#capabilities" className="hover:text-[#16D9D2] transition">
              Capabilities
            </a>
            <a href="#how-it-works" className="hover:text-[#16D9D2] transition">
              Journey Stages
            </a>
            <a href="#architecture" className="hover:text-[#16D9D2] transition">
              Privacy &amp; AI
            </a>
          </div>

          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18] shadow-md shadow-[#16D9D2]/20 transition hover:brightness-110"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/auth"
                  className="rounded-xl border border-slate-700 bg-[#0D1729] px-4 py-2 text-xs font-semibold text-slate-200 transition hover:border-[#16D9D2]/40 hover:text-white"
                >
                  Sign In
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18] shadow-md shadow-[#16D9D2]/20 transition hover:brightness-110"
                >
                  Get Started <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Two-Column Section */}
      <section className="relative z-10 mx-auto max-w-7xl px-6 pt-14 pb-20 lg:pt-20 lg:pb-24">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          {/* Left Column */}
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#8875FF]/35 bg-[#8875FF]/10 px-3.5 py-1.5 text-xs font-medium text-violet-200">
              <Radio className="h-3.5 w-3.5 text-[#16D9D2]" />
              Privacy-Preserving Personal Safety Intelligence
            </div>

            <h1 className="text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-[3.25rem] lg:leading-[1.1]">
              Intelligent journey protection{" "}
              <span className="bg-gradient-to-r from-[#16D9D2] via-cyan-200 to-[#8875FF] bg-clip-text text-transparent">
                without continuous surveillance.
              </span>
            </h1>

            <p className="max-w-xl text-base leading-relaxed text-slate-300">
              NIRVAA pairs a multi-stage safety state machine with explainable hybrid Rule + Random
              Forest risk analysis and backend-enforced disclosure tiers—so trusted contacts see
              only what each safety state authorizes.
            </p>

            <div className="flex flex-wrap items-center gap-3.5 pt-2">
              <Link
                to={user ? "/sessions/new" : "/auth?mode=register"}
                className="inline-flex items-center gap-2 rounded-xl bg-[#16D9D2] px-6 py-3 text-sm font-bold text-[#050B18] shadow-lg shadow-[#16D9D2]/20 transition hover:brightness-110"
              >
                {user ? "Start Safety Session" : "Create Protected Account"}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to={user ? "/simulator" : "/auth"}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-[#0D1729] px-6 py-3 text-sm font-semibold text-slate-200 transition hover:border-[#8875FF]/50 hover:text-white"
              >
                Launch GPS Simulator
              </Link>
            </div>

            <div className="grid grid-cols-3 gap-4 border-t border-slate-800/80 pt-6 text-xs">
              <div>
                <div className="font-bold text-white">5 Journey Stages</div>
                <div className="mt-0.5 text-slate-400">Strict state machine</div>
              </div>
              <div>
                <div className="font-bold text-[#16D9D2]">4 Disclosure Tiers</div>
                <div className="mt-0.5 text-slate-400">Backend &amp; WS enforced</div>
              </div>
              <div>
                <div className="font-bold text-[#8875FF]">ML-Independent</div>
                <div className="mt-0.5 text-slate-400">Always-ready SOS</div>
              </div>
            </div>
          </div>

          {/* Right Column: Safety Dashboard Architectural Illustration */}
          <div className="lg:col-span-6">
            <div className="nirvaa-glass relative rounded-3xl p-5 sm:p-6 shadow-2xl shadow-black/60">
              {/* Top Window Header */}
              <div className="flex items-center justify-between border-b border-white/10 pb-3.5">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#16D9D2]" />
                  <span className="text-xs font-semibold tracking-wide text-white">
                    NIRVAA LIVE TELEMETRY PREVIEW
                  </span>
                </div>
                <span className="rounded-full border border-amber-400/35 bg-amber-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-amber-200">
                  ILLUSTRATIVE ARCHITECTURE VIEW
                </span>
              </div>

              {/* Stylized Vector Route Map */}
              <div className="relative mt-4 overflow-hidden rounded-2xl border border-slate-800 bg-[#060D1D] p-4">
                <svg viewBox="0 0 480 210" className="h-44 w-full">
                  {/* Subtle grid lines */}
                  <g stroke="#1e293b" strokeWidth="0.7" opacity="0.55">
                    <line x1="0" y1="50" x2="480" y2="50" />
                    <line x1="0" y1="105" x2="480" y2="105" />
                    <line x1="0" y1="160" x2="480" y2="160" />
                    <line x1="120" y1="0" x2="120" y2="210" />
                    <line x1="240" y1="0" x2="240" y2="210" />
                    <line x1="360" y1="0" x2="360" y2="210" />
                  </g>

                  {/* Corridor glow */}
                  <path
                    d="M 55 162 C 145 148, 195 78, 285 92 C 345 100, 390 55, 430 42"
                    fill="none"
                    stroke="#16D9D2"
                    strokeOpacity="0.22"
                    strokeWidth="12"
                    strokeLinecap="round"
                  />
                  {/* Planned route */}
                  <path
                    d="M 55 162 C 145 148, 195 78, 285 92 C 345 100, 390 55, 430 42"
                    fill="none"
                    stroke="#16D9D2"
                    strokeWidth="2.5"
                    className="nirvaa-route-flow"
                  />

                  {/* Origin Marker */}
                  <circle cx="55" cy="162" r="9" fill="#0D1729" stroke="#16D9D2" strokeWidth="2.5" />
                  <text x="55" y="165.5" textAnchor="middle" fill="#16D9D2" fontSize="9" fontWeight="700">
                    A
                  </text>

                  {/* Current Location Marker */}
                  <circle
                    cx="265"
                    cy="90"
                    r="18"
                    fill="#16D9D2"
                    fillOpacity="0.16"
                    className="nirvaa-pulse-soft"
                  />
                  <circle cx="265" cy="90" r="7" fill="#16D9D2" stroke="#050B18" strokeWidth="2.5" />

                  {/* Destination Marker */}
                  <circle cx="430" cy="42" r="9" fill="#0D1729" stroke="#8875FF" strokeWidth="2.5" />
                  <text x="430" y="45.5" textAnchor="middle" fill="#8875FF" fontSize="9" fontWeight="700">
                    B
                  </text>
                </svg>

                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                  <span className="flex items-center gap-1.5 text-slate-200">
                    <MapPin className="h-3.5 w-3.5 text-[#16D9D2]" />
                    Corridor: Origin A → Meetup → Return
                  </span>
                  <span>OpenStreetMap + Leaflet Engine</span>
                </div>
              </div>

              {/* Journey Status Indicator */}
              <div className="mt-4 rounded-2xl border border-slate-800/90 bg-[#081122] p-3.5">
                <div className="flex items-center justify-between text-[11px] text-slate-400">
                  <span>JOURNEY STATE MACHINE</span>
                  <span className="font-semibold text-[#16D9D2]">ACTIVE • TRAVEL STAGE</span>
                </div>
                <div className="mt-2.5 grid grid-cols-5 gap-1.5 text-center text-[10px] font-semibold">
                  {["TRAVEL", "ARRIVAL", "MEETUP", "RETURN", "COMPLETED"].map((stage, i) => (
                    <div
                      key={stage}
                      className={`rounded-lg py-1.5 ${
                        i === 0
                          ? "border border-[#16D9D2]/50 bg-[#16D9D2]/15 text-[#16D9D2]"
                          : "border border-slate-800 bg-[#0D1729] text-slate-500"
                      }`}
                    >
                      {stage}
                    </div>
                  ))}
                </div>
              </div>

              {/* AI Risk & Privacy Cards */}
              <div className="mt-3.5 grid gap-3 sm:grid-cols-2">
                <div className="rounded-2xl border border-slate-800 bg-[#081122] p-3.5">
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>HYBRID AI RISK ENGINE</span>
                    <Cpu className="h-3.5 w-3.5 text-[#16D9D2]" />
                  </div>
                  <div className="mt-1.5 text-sm font-bold text-white">
                    Rules + Random Forest
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Live scoring &amp; confidence computed only from real or simulator session events.
                  </p>
                </div>

                <div className="rounded-2xl border border-[#8875FF]/30 bg-[#081122] p-3.5">
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>PRIVACY GUARDRAIL</span>
                    <EyeOff className="h-3.5 w-3.5 text-[#8875FF]" />
                  </div>
                  <div className="mt-1.5 text-sm font-bold text-violet-200">
                    NORMAL → STATUS_ONLY
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Exact coordinates withheld until WARNING, EMERGENCY, or explicit user consent.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities Grid */}
      <section id="capabilities" className="relative z-10 mx-auto max-w-7xl px-6 py-16">
        <div className="max-w-2xl">
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-[#16D9D2]">
            Platform Architecture
          </div>
          <h2 className="mt-2 text-2xl font-bold text-white sm:text-3xl">
            Built for verifiable safety, resilience, and user sovereignty
          </h2>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {CAPABILITIES.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="nirvaa-card nirvaa-card-interactive rounded-2xl p-6"
              >
                <div
                  className={`flex h-11 w-11 items-center justify-center rounded-xl border ${item.accent}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-white">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works: Journey Stages */}
      <section id="how-it-works" className="relative z-10 border-y border-slate-800/70 bg-[#081020]/70">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-[0.18em] text-[#8875FF]">
                How NIRVAA Works
              </div>
              <h2 className="mt-2 text-2xl font-bold text-white sm:text-3xl">
                Five deterministic journey stages + independent emergency path
              </h2>
            </div>
            <div className="inline-flex items-center gap-2 rounded-xl border border-rose-500/35 bg-rose-500/10 px-3.5 py-2 text-xs font-semibold text-rose-200">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              SOS &amp; Discreet Distress bypass stage locks &amp; ML dependency
            </div>
          </div>

          <div className="mt-10 grid gap-4 md:grid-cols-5">
            {JOURNEY_STAGES.map((st) => (
              <div
                key={st.stage}
                className="nirvaa-card rounded-2xl p-5 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-[#16D9D2]">{st.step}</span>
                    <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[10px] font-bold tracking-wider text-slate-300">
                      {st.stage}
                    </span>
                  </div>
                  <h3 className="mt-3 text-sm font-semibold text-white">{st.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-400">{st.desc}</p>
                </div>
                <div className="mt-4 flex items-center gap-1.5 text-[11px] font-medium text-slate-500">
                  <CheckCircle2 className="h-3.5 w-3.5 text-[#16D9D2]/70" />
                  Transition logged
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Privacy-First & Hybrid AI Section */}
      <section id="architecture" className="relative z-10 mx-auto max-w-7xl px-6 py-16">
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nirvaa-card rounded-3xl p-7 space-y-4">
            <div className="inline-flex items-center gap-2 rounded-lg border border-[#8875FF]/30 bg-[#8875FF]/10 px-3 py-1 text-xs font-semibold text-violet-200">
              <KeyRound className="h-3.5 w-3.5" />
              Privacy-First Architecture
            </div>
            <h3 className="text-xl font-bold text-white">
              Zero unguarded location exposure—at REST and over WebSockets
            </h3>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16D9D2]" />
                <span>
                  Per-state disclosure policies (<code className="text-cyan-200">NONE</code>,{" "}
                  <code className="text-cyan-200">STATUS_ONLY</code>,{" "}
                  <code className="text-cyan-200">APPROXIMATE</code>,{" "}
                  <code className="text-cyan-200">EXACT</code>) enforced server-side.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16D9D2]" />
                <span>
                  Temporary session sharing links stored strictly as HMAC-SHA256 hashes with
                  expiry, revocation, and full access audit logging.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16D9D2]" />
                <span>
                  Configurable retention windows and one-click GPS history purging.
                </span>
              </li>
            </ul>
          </div>

          <div className="nirvaa-card rounded-3xl p-7 space-y-4">
            <div className="inline-flex items-center gap-2 rounded-lg border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-3 py-1 text-xs font-semibold text-[#16D9D2]">
              <Activity className="h-3.5 w-3.5" />
              Explainable Hybrid Risk Engine
            </div>
            <h3 className="text-xl font-bold text-white">
              Transparent Rule + Random Forest evaluation with honest uncertainty
            </h3>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#8875FF]" />
                <span>
                  Combines deterministic kinematic/check-in rules with a trained Scikit-learn
                  Random Forest classifier (<code className="text-violet-200">joblib</code> artifact).
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#8875FF]" />
                <span>
                  Missing or low-accuracy GPS explicitly reduces <code className="text-violet-200">gps_reliability</code> and{" "}
                  <code className="text-violet-200">model_confidence</code> rather than inflating risk.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#8875FF]" />
                <span>
                  Every assessment reports triggered rules, feature contributions, and human-readable
                  rationale—with synthetic evaluation clearly disclosed.
                </span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-slate-800/80 bg-[#040914]">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-6 py-8 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="h-5 w-5 text-[#16D9D2]" />
            <span className="text-sm font-bold tracking-wider text-white">NIRVAA</span>
            <span className="text-xs text-slate-500">
              • Your Journey. Your Privacy. Your Safety.
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-5 text-xs text-slate-400">
            <Link to="/auth" className="hover:text-[#16D9D2]">
              Sign In
            </Link>
            <Link to="/auth?mode=register" className="hover:text-[#16D9D2]">
              Create Account
            </Link>
            <span>Simulated GPS &amp; SMS channels are explicitly labeled.</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
