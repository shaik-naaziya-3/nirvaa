import React, { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Navigation,
  Pause,
  Play,
  RotateCcw,
  SignalZero,
  Wifi,
  WifiOff,
} from "lucide-react";
import { Layout } from "../components/common/Layout";
import { SafetyMap } from "../components/map/SafetyMap";
import { nirvaaApi } from "../api/nirvaaApi";
import {
  clearDeliveredOfflineEvents,
  enqueueOfflineEvent,
  flushOfflineQueueWithBackoff,
  generateClientEventId,
  loadOfflineQueue,
} from "../services/offlineQueue";
import type {
  GpsEvent,
  QueuedOfflineEvent,
  RiskAssessment,
  SafetySession,
} from "../types/nirvaa";

export const GpsSimulatorPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialSessionId = searchParams.get("sessionId") || "";

  const [sessions, setSessions] = useState<SafetySession[]>([]);
  const [selectedId, setSelectedId] = useState<string>(initialSessionId);
  const [selectedSession, setSelectedSession] = useState<SafetySession | null>(null);
  const [gpsHistory, setGpsHistory] = useState<GpsEvent[]>([]);
  const [latestRisk, setLatestRisk] = useState<RiskAssessment | null>(null);

  const [running, setRunning] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const [speedMps, setSpeedMps] = useState(9);
  const [deviationMeters, setDeviationMeters] = useState(0);
  const [unexpectedStop, setUnexpectedStop] = useState(false);
  const [gpsSignalLost, setGpsSignalLost] = useState(false);
  const [internetOffline, setInternetOffline] = useState(false);
  const [gpsAccuracy, setGpsAccuracy] = useState(12);
  const [offlineQueue, setOfflineQueue] = useState<QueuedOfflineEvent[]>(() => loadOfflineQueue());
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const timerRef = useRef<number | null>(null);

  const loadSessions = useCallback(async () => {
    const list = await nirvaaApi.listSessions();
    setSessions(list);
    if (!selectedId && list.length > 0) {
      const active = list.find((s) => !["COMPLETED", "CANCELLED"].includes(s.lifecycle_status));
      setSelectedId((active || list[0]).id);
    }
  }, [selectedId]);

  const loadSessionDetails = useCallback(async (id: string) => {
    if (!id) return;
    const [sess, events, risks] = await Promise.all([
      nirvaaApi.getSession(id),
      nirvaaApi.listGpsEvents(id),
      nirvaaApi.listRiskAssessments(id),
    ]);
    setSelectedSession(sess);
    setGpsHistory(events);
    setLatestRisk(risks.length > 0 ? risks[risks.length - 1] : null);
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    if (selectedId) {
      void loadSessionDetails(selectedId);
    }
  }, [selectedId, loadSessionDetails]);

  const sendSimulatedTick = useCallback(async () => {
    if (!selectedSession) return;
    const route =
      selectedSession.planned_route && selectedSession.planned_route.length >= 2
        ? selectedSession.planned_route
        : [
            [selectedSession.origin_lat ?? 12.9784, selectedSession.origin_lng ?? 77.6408],
            [selectedSession.destination_lat ?? 12.9352, selectedSession.destination_lng ?? 77.6245],
          ];

    const idx = Math.min(stepIndex, route.length - 1);
    const [baseLat, baseLng] = route[idx];
    const devLatOffset = deviationMeters / 111320;
    const simLat = Number((baseLat + devLatOffset).toFixed(6));
    const simLng = Number((baseLng + devLatOffset * 0.6).toFixed(6));
    const effectiveSpeed = unexpectedStop ? 0.1 : speedMps;
    const clientEventId = generateClientEventId("sim-gps");

    const eventPayload = {
      client_event_id: clientEventId,
      latitude: gpsSignalLost ? null : simLat,
      longitude: gpsSignalLost ? null : simLng,
      accuracy_m: gpsSignalLost ? 999 : gpsAccuracy,
      speed_mps: effectiveSpeed,
      heading_deg: deviationMeters > 150 ? 120 : 35,
      gps_available: !gpsSignalLost,
      connectivity_status: internetOffline ? ("OFFLINE_QUEUED" as const) : ("ONLINE" as const),
      is_simulated: true,
      source: "SIMULATOR" as const,
      recorded_at: new Date().toISOString(),
    };

    if (internetOffline) {
      enqueueOfflineEvent("GPS_EVENT", selectedSession.id, eventPayload, clientEventId);
      setOfflineQueue(loadOfflineQueue());
      setStatusMessage(
        `Internet offline: queued simulated GPS event ${clientEventId.slice(0, 12)} locally with original timestamp.`
      );
    } else {
      try {
        const res = await nirvaaApi.submitGps(selectedSession.id, eventPayload);
        setLatestRisk(res.risk_assessment);
        setStatusMessage(
          `Simulated GPS ingested (${res.risk_assessment?.risk_category ?? "OK"} • score ${
            res.risk_assessment?.risk_score ?? 0
          }/100).`
        );
        await loadSessionDetails(selectedSession.id);
      } catch (err) {
        enqueueOfflineEvent("GPS_EVENT", selectedSession.id, eventPayload, clientEventId);
        setOfflineQueue(loadOfflineQueue());
        setStatusMessage(
          `Submit failed (${err instanceof Error ? err.message : "network"}); queued locally for retry.`
        );
      }
    }

    if (!unexpectedStop && idx < route.length - 1) {
      setStepIndex((prev) => prev + 1);
    }
  }, [
    deviationMeters,
    gpsAccuracy,
    gpsSignalLost,
    internetOffline,
    loadSessionDetails,
    selectedSession,
    speedMps,
    stepIndex,
    unexpectedStop,
  ]);

  useEffect(() => {
    if (!running) {
      if (timerRef.current) window.clearInterval(timerRef.current);
      return;
    }
    timerRef.current = window.setInterval(() => {
      void sendSimulatedTick();
    }, 2200);
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, [running, sendSimulatedTick]);

  const handleRestoreConnectivity = async () => {
    setInternetOffline(false);
    try {
      const res = await flushOfflineQueueWithBackoff();
      setOfflineQueue(loadOfflineQueue());
      if (res && selectedSession) {
        await loadSessionDetails(selectedSession.id);
        setStatusMessage(
          `Connectivity restored: synced ${res.delivered_count} queued event(s) (${res.duplicate_count} duplicates ignored).`
        );
      }
    } catch (err) {
      setOfflineQueue(loadOfflineQueue());
      setStatusMessage(err instanceof Error ? err.message : "Offline sync failed");
    }
  };

  const handleReset = () => {
    setRunning(false);
    setStepIndex(0);
    setDeviationMeters(0);
    setUnexpectedStop(false);
    setGpsSignalLost(false);
    setInternetOffline(false);
    setGpsAccuracy(12);
    setStatusMessage("Simulator parameters reset.");
  };

  const latestValid = [...gpsHistory]
    .reverse()
    .find((g) => g.latitude !== null && g.longitude !== null);
  const trail = gpsHistory
    .filter((g) => g.latitude !== null && g.longitude !== null)
    .map((g) => [g.latitude as number, g.longitude as number] as [number, number]);
  const center: [number, number] =
    latestValid?.latitude != null && latestValid?.longitude != null
      ? [latestValid.latitude, latestValid.longitude]
      : selectedSession?.origin_lat != null && selectedSession?.origin_lng != null
      ? [selectedSession.origin_lat, selectedSession.origin_lng]
      : [12.9784, 77.6408];

  return (
    <Layout activeSessionId={selectedId || null}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-400/40 bg-amber-500/15 px-3 py-1 text-[11px] font-semibold text-amber-200">
              <AlertTriangle className="h-3.5 w-3.5" />
              SIMULATED GPS TELEMETRY — NOT REAL DEVICE LOCATION
            </div>
            <h1 className="mt-2 text-2xl font-bold text-white sm:text-3xl">
              Interactive Map &amp; GPS Simulator
            </h1>
          </div>

          <select
            value={selectedId}
            onChange={(e) => {
              setRunning(false);
              setStepIndex(0);
              setSelectedId(e.target.value);
            }}
            className="nirvaa-input rounded-xl px-3.5 py-2 text-sm"
          >
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title} ({s.lifecycle_status})
              </option>
            ))}
          </select>
        </div>

        {statusMessage && (
          <div className="rounded-xl border border-[#16D9D2]/35 bg-[#16D9D2]/10 px-4 py-2.5 text-xs text-cyan-100">
            {statusMessage}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="nirvaa-card rounded-2xl p-5 space-y-5 lg:col-span-5">
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={!selectedSession}
                onClick={() => setRunning(!running)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold transition ${
                  running
                    ? "bg-amber-400 text-[#050B18]"
                    : "bg-[#16D9D2] text-[#050B18] hover:brightness-110"
                }`}
              >
                {running ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                {running
                  ? "Pause Simulation"
                  : stepIndex > 0
                  ? "Resume Simulation"
                  : "Start Simulation"}
              </button>
              <button
                type="button"
                disabled={!selectedSession}
                onClick={() => void sendSimulatedTick()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#16D9D2]/40 bg-[#16D9D2]/10 px-3 py-2 text-xs font-semibold text-[#16D9D2] hover:bg-[#16D9D2]/20"
              >
                <Navigation className="h-3.5 w-3.5" /> Step Once
              </button>
              <button
                type="button"
                onClick={handleReset}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-[#050B18] px-3 py-2 text-xs text-slate-300 hover:border-slate-600"
              >
                <RotateCcw className="h-3.5 w-3.5" /> Reset
              </button>
            </div>

            <div className="space-y-3.5 text-xs">
              <div>
                <div className="flex justify-between text-slate-300">
                  <span>Movement Speed</span>
                  <span className="font-semibold text-[#16D9D2]">{speedMps} m/s</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={25}
                  value={speedMps}
                  onChange={(e) => setSpeedMps(Number(e.target.value))}
                  className="mt-1.5 w-full accent-[#16D9D2]"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300">
                  <span>Simulated Route Deviation</span>
                  <span className="font-semibold text-amber-300">{deviationMeters} m</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={1200}
                  step={50}
                  value={deviationMeters}
                  onChange={(e) => setDeviationMeters(Number(e.target.value))}
                  className="mt-1.5 w-full accent-amber-400"
                />
              </div>

              <div>
                <div className="flex justify-between text-slate-300">
                  <span>GPS Accuracy Radius</span>
                  <span className="font-semibold text-slate-200">±{gpsAccuracy} m</span>
                </div>
                <input
                  type="range"
                  min={5}
                  max={400}
                  step={5}
                  value={gpsAccuracy}
                  onChange={(e) => setGpsAccuracy(Number(e.target.value))}
                  className="mt-1.5 w-full accent-[#8875FF]"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <button
                type="button"
                onClick={() => setUnexpectedStop(!unexpectedStop)}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                  unexpectedStop
                    ? "border-amber-400 bg-amber-500/20 text-amber-200"
                    : "border-slate-700 bg-[#050B18] text-slate-300 hover:border-slate-600"
                }`}
              >
                {unexpectedStop ? "Stop Active (Speed ~0)" : "Simulate Unexpected Stop"}
              </button>

              <button
                type="button"
                onClick={() => setGpsSignalLost(!gpsSignalLost)}
                className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                  gpsSignalLost
                    ? "border-rose-400 bg-rose-500/20 text-rose-200"
                    : "border-slate-700 bg-[#050B18] text-slate-300 hover:border-slate-600"
                }`}
              >
                <SignalZero className="h-3.5 w-3.5" />
                {gpsSignalLost ? "Restore GPS Signal" : "Simulate GPS Signal Loss"}
              </button>
            </div>

            <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3.5 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-white">
                  Connectivity &amp; Offline Queue
                </span>
                <button
                  type="button"
                  onClick={() =>
                    internetOffline ? void handleRestoreConnectivity() : setInternetOffline(true)
                  }
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-bold transition ${
                    internetOffline
                      ? "bg-[#16D9D2] text-[#050B18]"
                      : "border border-rose-500/40 bg-rose-500/15 text-rose-200"
                  }`}
                >
                  {internetOffline ? (
                    <>
                      <Wifi className="h-3.5 w-3.5" /> Restore Internet &amp; Sync
                    </>
                  ) : (
                    <>
                      <WifiOff className="h-3.5 w-3.5" /> Simulate Internet Loss
                    </>
                  )}
                </button>
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>
                  Queued: {offlineQueue.filter((q) => q.status === "queued").length} • Delivered:{" "}
                  {offlineQueue.filter((q) => q.status === "delivered").length} • Failed:{" "}
                  {offlineQueue.filter((q) => q.status === "failed").length}
                </span>
                {offlineQueue.some((q) => q.status === "delivered") && (
                  <button
                    type="button"
                    onClick={() => {
                      clearDeliveredOfflineEvents();
                      setOfflineQueue(loadOfflineQueue());
                    }}
                    className="text-[#16D9D2] hover:underline"
                  >
                    Clear delivered
                  </button>
                )}
              </div>
            </div>

            {latestRisk && (
              <div className="rounded-xl border border-[#16D9D2]/25 bg-[#050B18]/80 p-3.5 text-xs space-y-1">
                <div className="flex justify-between font-semibold">
                  <span className="text-white">
                    Hybrid Risk: {latestRisk.risk_score}/100 ({latestRisk.risk_category})
                  </span>
                  <span className="text-[#16D9D2]">
                    Conf: {(latestRisk.model_confidence * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="text-slate-400">{latestRisk.explainable_assessment}</div>
              </div>
            )}
          </div>

          <div className="nirvaa-card rounded-2xl p-5 lg:col-span-7 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
              <span>
                Latest Timestamp:{" "}
                {latestValid ? new Date(latestValid.recorded_at).toLocaleTimeString() : "None"}
              </span>
              <span>
                Accuracy: {latestValid?.accuracy_m ? `±${latestValid.accuracy_m}m` : "Unavailable"} •{" "}
                Deviation: {latestValid ? `${latestValid.route_deviation_m}m` : "0m"}
              </span>
            </div>
            <SafetyMap
              center={center}
              origin={
                selectedSession?.origin_lat != null && selectedSession?.origin_lng != null
                  ? [selectedSession.origin_lat, selectedSession.origin_lng]
                  : null
              }
              destination={
                selectedSession?.destination_lat != null && selectedSession?.destination_lng != null
                  ? [selectedSession.destination_lat, selectedSession.destination_lng]
                  : null
              }
              plannedRoute={selectedSession?.planned_route ?? []}
              trail={trail}
              currentLocation={
                latestValid?.latitude != null && latestValid?.longitude != null
                  ? [latestValid.latitude, latestValid.longitude]
                  : null
              }
              isSimulated={true}
              accuracyMeters={latestValid?.accuracy_m ?? gpsAccuracy}
              heightClass="h-[460px]"
            />
          </div>
        </div>
      </div>
    </Layout>
  );
};
