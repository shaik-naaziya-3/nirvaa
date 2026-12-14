import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, History, ShieldAlert } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { nirvaaApi } from "../api/nirvaaApi";
import type { IncidentEvent, NotificationEvent } from "../types/nirvaa";

export const IncidentHistoryPage: React.FC = () => {
  const [incidents, setIncidents] = useState<IncidentEvent[]>([]);
  const [notifications, setNotifications] = useState<NotificationEvent[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [inc, notif] = await Promise.all([
        nirvaaApi.listIncidents(),
        nirvaaApi.listNotifications(),
      ]);
      setIncidents(inc);
      setNotifications(notif);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-rose-400">
            Incident &amp; Alert Audit
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Emergency &amp; Incident History
          </h1>
          <p className="mt-0.5 text-sm text-slate-400">
            Auditable record of Manual SOS, Discreet Distress, ML-independence status, and
            notification delivery states.
          </p>
        </div>

        <div className="flex items-center gap-2.5 rounded-xl border border-amber-500/30 bg-amber-950/30 p-3.5 text-xs text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            NIRVAA does not dispatch police or external emergency services directly unless an
            authorized external gateway is integrated; simulated channels are explicitly labeled.
          </span>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="nirvaa-card rounded-2xl p-5 lg:col-span-7 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <History className="h-4 w-4 text-[#16D9D2]" />
              Incidents ({incidents.length})
            </div>

            {loading ? (
              <div className="space-y-2.5">
                <div className="h-20 animate-pulse rounded-xl bg-slate-800/50" />
                <div className="h-20 animate-pulse rounded-xl bg-slate-800/50" />
              </div>
            ) : incidents.length === 0 ? (
              <p className="text-xs text-slate-400">No emergency incidents recorded.</p>
            ) : (
              <div className="space-y-3">
                {incidents.map((inc) => (
                  <div
                    key={inc.id}
                    className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-4 text-xs space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <ShieldAlert className="h-4 w-4 text-rose-400" />
                        <span className="font-bold text-white">{inc.trigger_type}</span>
                        {inc.is_discreet && (
                          <span className="rounded bg-[#8875FF]/20 px-2 py-0.5 text-[10px] font-semibold text-violet-200">
                            DISCREET
                          </span>
                        )}
                        {inc.ml_independent && (
                          <span className="rounded bg-[#16D9D2]/15 px-2 py-0.5 text-[10px] font-semibold text-[#16D9D2]">
                            ML-INDEPENDENT
                          </span>
                        )}
                      </div>
                      <span className="rounded-full border border-slate-700 bg-[#0D1729] px-2.5 py-0.5 font-semibold text-[#16D9D2]">
                        {inc.status}
                      </span>
                    </div>

                    <div className="text-slate-400">
                      Triggered: {new Date(inc.triggered_at).toLocaleString()}
                      {inc.acknowledged_at &&
                        ` • Acknowledged: ${new Date(inc.acknowledged_at).toLocaleString()}`}
                      {inc.resolved_at &&
                        ` • Resolved: ${new Date(inc.resolved_at).toLocaleString()}`}
                    </div>

                    {inc.notes && <div className="text-slate-300">{inc.notes}</div>}

                    {(inc.status === "ACTIVE" || inc.status === "ACKNOWLEDGED") && (
                      <div className="flex gap-2 pt-1">
                        <button
                          type="button"
                          onClick={() =>
                            void nirvaaApi
                              .resolveIncident(inc.id, {
                                status: "RESOLVED",
                                resolution_notes: "Resolved from Incident History",
                              })
                              .then(loadAll)
                          }
                          className="inline-flex items-center gap-1 rounded-lg bg-[#16D9D2] px-3 py-1.5 font-bold text-[#050B18]"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Resolve
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            void nirvaaApi
                              .resolveIncident(inc.id, {
                                status: "FALSE_ALARM",
                                resolution_notes: "Marked as false alarm",
                              })
                              .then(loadAll)
                          }
                          className="rounded-lg border border-slate-700 bg-[#0D1729] px-3 py-1.5 text-slate-200"
                        >
                          False Alarm
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="nirvaa-card rounded-2xl p-5 lg:col-span-5 space-y-3">
            <h2 className="text-sm font-semibold text-white">Notification Delivery Log</h2>
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-400">No notification events recorded.</p>
            ) : (
              <div className="space-y-2.5 max-h-[540px] overflow-y-auto pr-1">
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-white">{n.channel}</span>
                      <span
                        className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                          n.delivery_status === "DELIVERED"
                            ? "bg-emerald-500/20 text-emerald-200"
                            : n.delivery_status === "FAILED"
                            ? "bg-rose-500/20 text-rose-200"
                            : "bg-amber-500/20 text-amber-200"
                        }`}
                      >
                        {n.delivery_status}
                      </span>
                    </div>
                    <div className="text-slate-300">{n.recipient_label}</div>
                    <div className="text-slate-400">{n.message}</div>
                    <div className="text-[10px] text-slate-500">
                      Original timestamp: {new Date(n.original_timestamp).toLocaleString()} •{" "}
                      {n.is_simulated ? "SIMULATED CHANNEL" : "IN-APP/WS"}
                    </div>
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
