import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Activity,
  CheckCircle2,
  Compass,
  Copy,
  Link2,
  MapPin,
  Pause,
  Play,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { Layout } from "../components/common/Layout";
import { SafetyMap } from "../components/map/SafetyMap";
import { buildWsUrl } from "../api/client";
import { nirvaaApi } from "../api/nirvaaApi";
import type {
  GpsEvent,
  NearbyAssistanceResponse,
  RiskAssessment,
  SafetySession,
  SessionTransition,
  TemporaryAccessToken,
} from "../types/nirvaa";

const STAGES = ["TRAVEL", "ARRIVAL", "MEETUP", "RETURN", "COMPLETED"];

export const LiveSafetyDashboardPage: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [session, setSession] = useState<SafetySession | null>(null);
  const [transitions, setTransitions] = useState<SessionTransition[]>([]);
  const [gpsEvents, setGpsEvents] = useState<GpsEvent[]>([]);
  const [risks, setRisks] = useState<RiskAssessment[]>([]);
  const [shareTokens, setShareTokens] = useState<TemporaryAccessToken[]>([]);
  const [newShareUrl, setNewShareUrl] = useState<string | null>(null);
  const [assistance, setAssistance] = useState<NearbyAssistanceResponse | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!sessionId) return;
    try {
      const [sess, trans, gps, riskList, tokens] = await Promise.all([
        nirvaaApi.getSession(sessionId),
        nirvaaApi.listTransitions(sessionId),
        nirvaaApi.listGpsEvents(sessionId),
        nirvaaApi.listRiskAssessments(sessionId),
        nirvaaApi.listShareTokens(sessionId).catch(() => []),
      ]);
      setSession(sess);
      setTransitions(trans);
      setGpsEvents(gps);
      setRisks(riskList);
      setShareTokens(tokens);

      const latestValid = [...gps]
        .reverse()
        .find((g) => g.latitude !== null && g.longitude !== null);
      const lat = latestValid?.latitude ?? sess.origin_lat;
      const lng = latestValid?.longitude ?? sess.origin_lng;
      if (lat !== null && lng !== null) {
        const assist = await nirvaaApi.getNearbyAssistance(lat, lng);
        setAssistance(assist);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load session");
    }
  }, [sessionId]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!sessionId) return;
    const ws = new WebSocket(buildWsUrl(`/sessions/${sessionId}`));
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = () => {
      void loadAll();
    };
    return () => ws.close();
  }, [sessionId, loadAll]);

  const handleAction = async (action: string) => {
    if (!sessionId) return;
    setError(null);
    try {
      await nirvaaApi.transitionSession(sessionId, { action });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transition rejected");
    }
  };

  const handleCreateShareLink = async () => {
    if (!sessionId) return;
    setError(null);
    try {
      const created = await nirvaaApi.createShareToken({
        session_id: sessionId,
        label: "Temporary Guardian Link",
        expires_in_minutes: 60,
        max_disclosure_level: "POLICY_BASED",
      });
      setNewShareUrl(`${window.location.origin}${created.share_path}`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create share link");
    }
  };

  const handleRevokeToken = async (tokenId: string) => {
    try {
      await nirvaaApi.revokeShareToken(tokenId);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not revoke link");
    }
  };

  const latestRisk = risks.length > 0 ? risks[risks.length - 1] : null;
  const latestGps = [...gpsEvents]
    .reverse()
    .find((g) => g.latitude !== null && g.longitude !== null);
  const trail = gpsEvents
    .filter((g) => g.latitude !== null && g.longitude !== null)
    .map((g) => [g.latitude as number, g.longitude as number] as [number, number]);

  const center: [number, number] =
    latestGps?.latitude != null && latestGps?.longitude != null
      ? [latestGps.latitude, latestGps.longitude]
      : session?.origin_lat != null && session?.origin_lng != null
      ? [session.origin_lat, session.origin_lng]
      : [12.9784, 77.6408];

  return (
    <Layout activeSessionId={sessionId}>
      {!session ? (
        <div className="space-y-4">
          {error ? (
            <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 p-4 text-sm text-rose-200">
              {error}
            </div>
          ) : (
            <div className="nirvaa-card rounded-2xl p-8 flex items-center gap-3 text-sm text-slate-300">
              <div className="h-5 w-5 animate-spin rounded-full border-2 border-[#16D9D2]/30 border-t-[#16D9D2]" />
              Loading live safety session...
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold uppercase tracking-wider">
                <span className="text-[#16D9D2]">LIVE SAFETY MONITOR</span>
                <span className="text-slate-600">•</span>
                <span className={wsConnected ? "text-emerald-300" : "text-amber-300"}>
                  {wsConnected ? "WebSocket Live" : "Reconnecting"}
                </span>
                <span className="text-slate-600">•</span>
                <span className="text-[#8875FF]">Disclosure: {session.disclosure_state}</span>
              </div>
              <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">{session.title}</h1>
            </div>

            <div className="flex flex-wrap gap-2">
              <Link
                to={`/simulator?sessionId=${session.id}`}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#16D9D2]/40 bg-[#16D9D2]/10 px-3.5 py-2 text-xs font-semibold text-[#16D9D2] transition hover:bg-[#16D9D2]/20"
              >
                <Compass className="h-4 w-4" />
                Open GPS Simulator
              </Link>
              <Link
                to={`/risk-analysis?sessionId=${session.id}`}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#8875FF]/40 bg-[#8875FF]/15 px-3.5 py-2 text-xs font-semibold text-violet-200 transition hover:bg-[#8875FF]/25"
              >
                <Activity className="h-4 w-4" />
                AI Risk Breakdown
              </Link>
            </div>
          </div>

          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-4 py-2.5 text-xs text-rose-200">
              {error}
            </div>
          )}

          {/* Stage Progress & State Machine Controls */}
          <div className="nirvaa-card rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-sm font-semibold text-white">
                Multi-Stage Journey State Machine
              </div>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-full border border-slate-700 bg-[#050B18] px-3 py-1 text-slate-200">
                  Lifecycle: <strong className="text-[#16D9D2]">{session.lifecycle_status}</strong>
                </span>
                <span className="rounded-full border border-slate-700 bg-[#050B18] px-3 py-1 text-slate-200">
                  Confirmation: <strong className="text-[#8875FF]">{session.confirmation_status}</strong>
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
              {STAGES.map((stage, idx) => {
                const currentIdx = STAGES.indexOf(session.journey_stage);
                const reached = idx <= currentIdx;
                const isCurrent = stage === session.journey_stage;
                return (
                  <div
                    key={stage}
                    className={`rounded-xl border p-2.5 text-center text-xs font-bold tracking-wide transition ${
                      isCurrent
                        ? "border-[#16D9D2] bg-[#16D9D2]/15 text-[#16D9D2]"
                        : reached
                        ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-300"
                        : "border-slate-800 bg-[#050B18]/60 text-slate-500"
                    }`}
                  >
                    {stage}
                  </div>
                );
              })}
            </div>

            <div className="flex flex-wrap gap-2">
              {session.lifecycle_status === "CREATED" && (
                <button
                  type="button"
                  onClick={() => handleAction("START")}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18]"
                >
                  <Play className="h-3.5 w-3.5" /> Start Session
                </button>
              )}
              {["ACTIVE", "WARNING"].includes(session.lifecycle_status) && (
                <>
                  <button
                    type="button"
                    onClick={() => handleAction("CONFIRM_STAGE")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#16D9D2] px-3.5 py-2 text-xs font-bold text-[#050B18]"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Confirm Stage Safe
                  </button>
                  {session.journey_stage !== "COMPLETED" && (
                    <button
                      type="button"
                      onClick={() => handleAction("ADVANCE_STAGE")}
                      className="rounded-xl border border-[#16D9D2]/40 bg-[#16D9D2]/10 px-3.5 py-2 text-xs font-semibold text-[#16D9D2] hover:bg-[#16D9D2]/20"
                    >
                      Advance to Next Stage
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => handleAction("PAUSE")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-[#050B18] px-3 py-2 text-xs text-slate-200 hover:border-slate-600"
                  >
                    <Pause className="h-3.5 w-3.5" /> Pause
                  </button>
                  <button
                    type="button"
                    onClick={() => handleAction("MARK_MISSED_CHECKIN")}
                    className="rounded-xl border border-amber-500/40 bg-amber-500/15 px-3 py-2 text-xs font-semibold text-amber-200 hover:bg-amber-500/25"
                  >
                    Simulate Missed Check-in
                  </button>
                </>
              )}
              {session.lifecycle_status === "PAUSED" && (
                <button
                  type="button"
                  onClick={() => handleAction("RESUME")}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18]"
                >
                  <Play className="h-3.5 w-3.5" /> Resume
                </button>
              )}
              {session.journey_stage === "RETURN" &&
                !["COMPLETED", "CANCELLED"].includes(session.lifecycle_status) && (
                  <button
                    type="button"
                    onClick={() => handleAction("COMPLETE")}
                    className="rounded-xl bg-[#8875FF] px-4 py-2 text-xs font-bold text-white hover:brightness-110"
                  >
                    Complete Safely
                  </button>
                )}
            </div>
          </div>

          {/* Map + Risk + Temporary Sharing */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="nirvaa-card rounded-2xl p-5 lg:col-span-7 space-y-3">
              <div className="flex items-center justify-between text-sm font-semibold text-white">
                <span className="flex items-center gap-2">
                  <MapPin className="h-4 w-4 text-[#16D9D2]" /> Live Safety Map
                </span>
                {latestGps?.is_simulated && (
                  <span className="rounded-full border border-amber-400/40 bg-amber-500/15 px-2.5 py-0.5 text-[10px] font-semibold text-amber-200">
                    SIMULATED GPS DATA
                  </span>
                )}
              </div>
              <SafetyMap
                center={center}
                origin={
                  session.origin_lat != null && session.origin_lng != null
                    ? [session.origin_lat, session.origin_lng]
                    : null
                }
                destination={
                  session.destination_lat != null && session.destination_lng != null
                    ? [session.destination_lat, session.destination_lng]
                    : null
                }
                plannedRoute={session.planned_route}
                trail={trail}
                currentLocation={
                  latestGps?.latitude != null && latestGps?.longitude != null
                    ? [latestGps.latitude, latestGps.longitude]
                    : null
                }
                isSimulated={latestGps?.is_simulated ?? true}
                accuracyMeters={latestGps?.accuracy_m ?? null}
                assistanceItems={assistance?.items ?? []}
                heightClass="h-80"
              />
            </div>

            <div className="space-y-5 lg:col-span-5">
              <div className="nirvaa-card rounded-2xl p-5 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-white">Latest Hybrid Risk</span>
                  <span className="rounded-md bg-[#050B18] px-2 py-0.5 text-xs font-semibold text-[#16D9D2]">
                    {latestRisk ? latestRisk.risk_category : "Awaiting GPS"}
                  </span>
                </div>
                {latestRisk ? (
                  <>
                    <div className="flex items-baseline gap-3">
                      <span className="text-3xl font-extrabold text-[#16D9D2]">
                        {latestRisk.risk_score}
                      </span>
                      <span className="text-xs text-slate-400">
                        / 100 (Rule: {latestRisk.rule_score}, ML:{" "}
                        {latestRisk.ml_risk_score ?? "N/A"})
                      </span>
                    </div>
                    <div className="text-xs text-slate-300">
                      Confidence: {(latestRisk.model_confidence * 100).toFixed(0)}% • GPS
                      Reliability: {(latestRisk.gps_reliability * 100).toFixed(0)}%
                    </div>
                    <p className="text-xs leading-relaxed text-slate-400">
                      {latestRisk.explainable_assessment}
                    </p>
                  </>
                ) : (
                  <p className="text-xs text-slate-400">
                    Run the GPS simulator or submit a check-in to generate live risk evaluation.
                  </p>
                )}
              </div>

              <div className="nirvaa-card rounded-2xl p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-sm font-semibold text-white">
                    <Link2 className="h-4 w-4 text-[#8875FF]" /> Temporary Sharing Links
                  </span>
                  <button
                    type="button"
                    onClick={handleCreateShareLink}
                    className="rounded-lg bg-[#8875FF] px-3 py-1 text-xs font-bold text-white transition hover:brightness-110"
                  >
                    + Create 1h Link
                  </button>
                </div>

                {newShareUrl && (
                  <div className="rounded-xl border border-[#16D9D2]/40 bg-[#16D9D2]/10 p-3 text-xs">
                    <div className="font-semibold text-[#16D9D2]">
                      Copy now (token is HMAC-hashed server-side and cannot be shown again):
                    </div>
                    <div className="mt-1.5 flex items-center gap-2">
                      <input
                        readOnly
                        value={newShareUrl}
                        className="nirvaa-input w-full rounded-lg px-2.5 py-1 text-[11px]"
                      />
                      <button
                        type="button"
                        onClick={() => navigator.clipboard?.writeText(newShareUrl)}
                        className="rounded-lg border border-slate-700 bg-[#050B18] p-1.5 text-slate-200 hover:border-[#16D9D2]/50"
                        title="Copy URL"
                      >
                        <Copy className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                )}

                <div className="space-y-2">
                  {shareTokens.length === 0 ? (
                    <p className="text-xs text-slate-400">No temporary links issued yet.</p>
                  ) : (
                    shareTokens.map((t) => (
                      <div
                        key={t.id}
                        className="flex items-center justify-between rounded-xl border border-slate-800 bg-[#050B18]/70 px-3 py-2 text-xs"
                      >
                        <div>
                          <div className="font-medium text-white">{t.label}</div>
                          <div className="text-[11px] text-slate-400">
                            Views: {t.view_count} •{" "}
                            {t.revoked_at
                              ? "Revoked"
                              : `Expires ${new Date(t.expires_at).toLocaleTimeString()}`}
                          </div>
                        </div>
                        {!t.revoked_at && (
                          <button
                            type="button"
                            onClick={() => handleRevokeToken(t.id)}
                            className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-2.5 py-1 text-[11px] font-semibold text-rose-200 hover:bg-rose-500/35"
                          >
                            <Trash2 className="h-3 w-3" /> Revoke
                          </button>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Nearby Assistance & Transition Audit */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="nirvaa-card rounded-2xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white">Nearby Assistance Points</h3>
                <span className="text-[11px] font-medium text-[#16D9D2]">
                  {assistance?.data_source || "Loading..."}
                </span>
              </div>
              {assistance && (
                <>
                  <div className="flex items-start gap-2 rounded-xl border border-amber-500/30 bg-amber-950/30 p-3 text-[11px] text-amber-200">
                    <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
                    <span>{assistance.disclaimer}</span>
                  </div>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    {assistance.items.map((item) => (
                      <div
                        key={item.id}
                        className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3 text-xs"
                      >
                        <div className="font-semibold text-white">{item.name}</div>
                        <div className="text-[#16D9D2]">
                          {item.category.toUpperCase()} • {item.distance_m}m
                        </div>
                        <div className="mt-1 text-slate-400">{item.address}</div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>

            <div className="nirvaa-card rounded-2xl p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">State Transition Audit Log</h3>
              <div className="max-h-72 overflow-y-auto space-y-2 pr-1">
                {transitions.map((tr) => (
                  <div
                    key={tr.id}
                    className="rounded-xl border border-slate-800 bg-[#050B18]/70 px-3.5 py-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#16D9D2]">
                        {tr.from_stage} ({tr.from_lifecycle_status}) → {tr.to_stage} (
                        {tr.to_lifecycle_status})
                      </span>
                      <span className="text-[10px] text-slate-500">
                        {new Date(tr.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] text-slate-400">
                      [{tr.trigger_source}] {tr.reason || tr.transition_type}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
};
