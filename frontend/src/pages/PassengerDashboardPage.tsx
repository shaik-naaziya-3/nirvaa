import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Bell,
  CheckCircle2,
  Compass,
  Lock,
  PlusCircle,
  ShieldAlert,
  Users,
} from "lucide-react";
import { Layout } from "../components/common/Layout";
import { useAuth } from "../context/AuthContext";
import { nirvaaApi } from "../api/nirvaaApi";
import type { EmergencyContact, NotificationEvent, SafetySession } from "../types/nirvaa";

export const PassengerDashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [sessions, setSessions] = useState<SafetySession[]>([]);
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [notifications, setNotifications] = useState<NotificationEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    try {
      const [sessRes, contactsRes, notifRes] = await Promise.all([
        nirvaaApi.listSessions(),
        nirvaaApi.listContacts(),
        nirvaaApi.listNotifications(),
      ]);
      setSessions(sessRes);
      setContacts(contactsRes);
      setNotifications(notifRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  const activeSession = sessions.find(
    (s) => !["COMPLETED", "CANCELLED"].includes(s.lifecycle_status)
  );
  const acceptedContacts = contacts.filter((c) => c.invitation_status === "ACCEPTED");

  const quickConfirm = async (sessionId: string) => {
    try {
      await nirvaaApi.transitionSession(sessionId, {
        action: "CHECKIN",
        reason: "Quick safety check-in from Passenger Dashboard",
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Check-in failed");
    }
  };

  return (
    <Layout activeSessionId={activeSession?.id}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#16D9D2]">
              Passenger Command Center
            </div>
            <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
              Welcome, {user?.full_name || "Passenger"}
            </h1>
            <p className="mt-0.5 text-sm text-slate-400">
              Monitor active journeys, confirm stage checkpoints, and govern trusted-contact
              visibility.
            </p>
          </div>
          <Link
            to="/sessions/new"
            className="inline-flex items-center gap-2 rounded-xl bg-[#16D9D2] px-4 py-2.5 text-xs font-bold text-[#050B18] shadow-lg shadow-[#16D9D2]/15 transition hover:brightness-110"
          >
            <PlusCircle className="h-4 w-4" />
            New Safety Session
          </Link>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {/* Active Session Highlight */}
        <div className="nirvaa-card rounded-2xl p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#16D9D2]">
                Active Journey Monitor
              </span>
              <h2 className="mt-1 text-xl font-bold text-white">
                {loading
                  ? "Checking active sessions..."
                  : activeSession
                  ? activeSession.title
                  : "No active safety session"}
              </h2>
            </div>
            {activeSession && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-3 py-1 text-xs font-semibold text-[#16D9D2]">
                  Stage: {activeSession.journey_stage}
                </span>
                <span
                  className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                    activeSession.lifecycle_status === "EMERGENCY"
                      ? "border-rose-500/50 bg-rose-500/20 text-rose-200"
                      : activeSession.lifecycle_status === "WARNING"
                      ? "border-amber-500/50 bg-amber-500/20 text-amber-200"
                      : "border-emerald-500/40 bg-emerald-500/15 text-emerald-200"
                  }`}
                >
                  {activeSession.lifecycle_status}
                </span>
              </div>
            )}
          </div>

          {loading ? (
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="h-16 animate-pulse rounded-xl bg-slate-800/50" />
              ))}
            </div>
          ) : activeSession ? (
            <div className="mt-5 space-y-4">
              <div className="grid gap-3 text-sm sm:grid-cols-3">
                <div className="rounded-xl border border-slate-800/90 bg-[#050B18]/70 p-3.5">
                  <div className="text-[11px] text-slate-400">Corridor</div>
                  <div className="mt-1 font-semibold text-white">
                    {activeSession.origin_label} → {activeSession.destination_label}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800/90 bg-[#050B18]/70 p-3.5">
                  <div className="text-[11px] text-slate-400">Confirmation Status</div>
                  <div className="mt-1 font-semibold text-[#16D9D2]">
                    {activeSession.confirmation_status} (Missed:{" "}
                    {activeSession.missed_checkins_count})
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800/90 bg-[#050B18]/70 p-3.5">
                  <div className="text-[11px] text-slate-400">Disclosure State</div>
                  <div className="mt-1 font-semibold text-[#8875FF]">
                    {activeSession.disclosure_state}
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-3">
                <Link
                  to={`/sessions/${activeSession.id}`}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18] transition hover:brightness-110"
                >
                  Open Live Safety Dashboard <ArrowRight className="h-3.5 w-3.5" />
                </Link>
                <Link
                  to={`/simulator?sessionId=${activeSession.id}`}
                  className="inline-flex items-center gap-2 rounded-xl border border-[#8875FF]/40 bg-[#8875FF]/15 px-4 py-2 text-xs font-semibold text-violet-200 transition hover:bg-[#8875FF]/25"
                >
                  <Compass className="h-3.5 w-3.5" />
                  Launch GPS Simulator
                </Link>
                {["ACTIVE", "WARNING"].includes(activeSession.lifecycle_status) && (
                  <button
                    type="button"
                    onClick={() => quickConfirm(activeSession.id)}
                    className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-[#050B18]/80 px-4 py-2 text-xs font-semibold text-slate-200 transition hover:border-[#16D9D2]/40 hover:text-white"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#16D9D2]" />
                    I&apos;m Safe (Check-in)
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
              <p className="text-sm text-slate-400">
                Create a multi-stage session to enable corridor monitoring, hybrid AI risk analysis,
                and privacy-governed sharing with trusted contacts.
              </p>
              <Link
                to="/sessions/new"
                className="rounded-xl border border-[#16D9D2]/40 bg-[#16D9D2]/10 px-4 py-2 text-xs font-semibold text-[#16D9D2] hover:bg-[#16D9D2]/20"
              >
                Create Session
              </Link>
            </div>
          )}
        </div>

        {/* Summary Metrics */}
        <div className="grid gap-4 sm:grid-cols-3">
          <Link
            to="/trusted-contacts"
            className="nirvaa-card nirvaa-card-interactive rounded-2xl p-5"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">Accepted Trusted Contacts</span>
              <div className="rounded-lg bg-[#16D9D2]/10 p-2 text-[#16D9D2]">
                <Users className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-white">{acceptedContacts.length}</div>
            <div className="mt-1 text-xs text-slate-400">
              {contacts.length} total invitation(s)
            </div>
          </Link>

          <Link to="/privacy" className="nirvaa-card nirvaa-card-interactive rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">Privacy &amp; Temporary Links</span>
              <div className="rounded-lg bg-[#8875FF]/15 p-2 text-[#8875FF]">
                <Lock className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-white">State-Scoped</div>
            <div className="mt-1 text-xs text-slate-400">
              NORMAL / WARNING / EMERGENCY disclosure rules
            </div>
          </Link>

          <Link
            to="/risk-analysis"
            className="nirvaa-card nirvaa-card-interactive rounded-2xl p-5"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">Total Safety Sessions</span>
              <div className="rounded-lg bg-[#16D9D2]/10 p-2 text-[#16D9D2]">
                <Activity className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-white">{sessions.length}</div>
            <div className="mt-1 text-xs text-slate-400">Inspect AI risk &amp; history</div>
          </Link>
        </div>

        {/* Recent Sessions & Notifications */}
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nirvaa-card rounded-2xl p-5">
            <h3 className="text-sm font-semibold text-white">Recent Safety Sessions</h3>
            {loading ? (
              <div className="mt-3 space-y-2">
                <div className="h-12 animate-pulse rounded-xl bg-slate-800/50" />
                <div className="h-12 animate-pulse rounded-xl bg-slate-800/50" />
              </div>
            ) : sessions.length === 0 ? (
              <p className="mt-3 text-xs text-slate-400">No sessions created yet.</p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {sessions.slice(0, 5).map((s) => (
                  <Link
                    key={s.id}
                    to={`/sessions/${s.id}`}
                    className="flex items-center justify-between rounded-xl border border-slate-800/90 bg-[#050B18]/70 px-3.5 py-2.5 transition hover:border-[#16D9D2]/40"
                  >
                    <div>
                      <div className="text-sm font-semibold text-white">{s.title}</div>
                      <div className="text-xs text-slate-400">
                        {s.origin_label} → {s.destination_label} • Stage {s.journey_stage}
                      </div>
                    </div>
                    <span className="rounded-lg border border-slate-700 bg-[#0D1729] px-2.5 py-1 text-xs font-semibold text-[#16D9D2]">
                      {s.lifecycle_status}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="nirvaa-card rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Recent Notifications</h3>
              <Bell className="h-4 w-4 text-[#16D9D2]" />
            </div>
            {notifications.length === 0 ? (
              <p className="mt-3 text-xs text-slate-400">No notification events yet.</p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {notifications.slice(0, 5).map((n) => (
                  <div
                    key={n.id}
                    className="rounded-xl border border-slate-800/90 bg-[#050B18]/70 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{n.title}</span>
                      <span className="rounded border border-slate-700 bg-[#0D1729] px-2 py-0.5 text-[10px] font-semibold text-[#16D9D2]">
                        {n.delivery_status}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-400">{n.message}</p>
                    {n.is_simulated && (
                      <div className="mt-1.5 inline-flex items-center gap-1 rounded bg-amber-500/10 px-2 py-0.5 text-[10px] text-amber-300">
                        <ShieldAlert className="h-3 w-3" /> Simulated Channel ({n.channel})
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
};
