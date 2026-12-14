import React, { useEffect, useState } from "react";
import { Lock, Save, Trash2 } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { nirvaaApi } from "../api/nirvaaApi";
import type { AccessLog, PrivacyPreference } from "../types/nirvaa";

export const PrivacySettingsPage: React.FC = () => {
  const [prefs, setPrefs] = useState<PrivacyPreference | null>(null);
  const [logs, setLogs] = useState<AccessLog[]>([]);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadAll = async () => {
    const [p, l] = await Promise.all([nirvaaApi.getPrivacy(), nirvaaApi.listAccessLogs()]);
    setPrefs(p);
    setLogs(l);
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prefs) return;
    setSaving(true);
    setStatusMsg(null);
    try {
      const updated = await nirvaaApi.updatePrivacy({
        share_with_trusted_contacts: prefs.share_with_trusted_contacts,
        normal_disclosure_level: prefs.normal_disclosure_level,
        warning_disclosure_level: prefs.warning_disclosure_level,
        emergency_disclosure_level: prefs.emergency_disclosure_level,
        completed_disclosure_level: prefs.completed_disclosure_level,
        allow_temporary_links: prefs.allow_temporary_links,
        allow_ml_risk_assessment: prefs.allow_ml_risk_assessment,
        location_retention_hours: prefs.location_retention_hours,
        auto_purge_location_on_complete: prefs.auto_purge_location_on_complete,
      });
      setPrefs(updated);
      setStatusMsg("Privacy preferences saved and enforced immediately on backend & WebSockets.");
    } finally {
      setSaving(false);
    }
  };

  const handlePurgeOld = async () => {
    const res = await nirvaaApi.purgeLocations();
    setStatusMsg(res.message);
  };

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#8875FF]">
            Privacy Controls &amp; Audit
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Privacy &amp; Security Settings
          </h1>
          <p className="mt-0.5 text-sm text-slate-400">
            Configure state-dependent disclosure policies, ML opt-in, retention periods, and inspect
            every location access attempt.
          </p>
        </div>

        {statusMsg && (
          <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/50 px-4 py-2.5 text-xs text-emerald-200">
            {statusMsg}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          {prefs && (
            <form
              onSubmit={handleSave}
              className="nirvaa-card rounded-2xl p-6 space-y-5 lg:col-span-6"
            >
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <Lock className="h-4 w-4 text-[#8875FF]" />
                Disclosure &amp; Retention Policy
              </div>

              <div className="space-y-2.5 text-xs text-slate-300">
                <label className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={prefs.share_with_trusted_contacts}
                    onChange={(e) =>
                      setPrefs({ ...prefs, share_with_trusted_contacts: e.target.checked })
                    }
                    className="accent-[#16D9D2]"
                  />
                  Allow sharing with accepted trusted contacts
                </label>
                <label className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={prefs.allow_temporary_links}
                    onChange={(e) => setPrefs({ ...prefs, allow_temporary_links: e.target.checked })}
                    className="accent-[#16D9D2]"
                  />
                  Allow temporary session-specific sharing links
                </label>
                <label className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={prefs.allow_ml_risk_assessment}
                    onChange={(e) =>
                      setPrefs({ ...prefs, allow_ml_risk_assessment: e.target.checked })
                    }
                    className="accent-[#16D9D2]"
                  />
                  Allow Random Forest ML scoring (falls back to rule engine if disabled)
                </label>
                <label className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={prefs.auto_purge_location_on_complete}
                    onChange={(e) =>
                      setPrefs({ ...prefs, auto_purge_location_on_complete: e.target.checked })
                    }
                    className="accent-[#16D9D2]"
                  />
                  Auto-purge stored GPS coordinates when session completes
                </label>
              </div>

              <div className="grid gap-3.5 sm:grid-cols-2 text-xs">
                <div>
                  <label className="block text-slate-400">NORMAL State Disclosure</label>
                  <select
                    value={prefs.normal_disclosure_level}
                    onChange={(e) =>
                      setPrefs({
                        ...prefs,
                        normal_disclosure_level: e.target
                          .value as PrivacyPreference["normal_disclosure_level"],
                      })
                    }
                    className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-xs"
                  >
                    <option value="NONE">NONE</option>
                    <option value="STATUS_ONLY">STATUS_ONLY (No coordinates)</option>
                    <option value="APPROXIMATE">APPROXIMATE (~1.1 km)</option>
                    <option value="EXACT">EXACT</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-400">WARNING State Disclosure</label>
                  <select
                    value={prefs.warning_disclosure_level}
                    onChange={(e) =>
                      setPrefs({
                        ...prefs,
                        warning_disclosure_level: e.target
                          .value as PrivacyPreference["warning_disclosure_level"],
                      })
                    }
                    className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-xs"
                  >
                    <option value="STATUS_ONLY">STATUS_ONLY</option>
                    <option value="APPROXIMATE">APPROXIMATE (~1.1 km)</option>
                    <option value="EXACT">EXACT</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-400">EMERGENCY State Disclosure</label>
                  <select
                    value={prefs.emergency_disclosure_level}
                    onChange={(e) =>
                      setPrefs({
                        ...prefs,
                        emergency_disclosure_level: e.target
                          .value as PrivacyPreference["emergency_disclosure_level"],
                      })
                    }
                    className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-xs"
                  >
                    <option value="APPROXIMATE">APPROXIMATE</option>
                    <option value="EXACT">EXACT</option>
                  </select>
                </div>

                <div>
                  <label className="block text-slate-400">COMPLETED State Disclosure</label>
                  <select
                    value={prefs.completed_disclosure_level}
                    onChange={(e) =>
                      setPrefs({
                        ...prefs,
                        completed_disclosure_level: e.target
                          .value as PrivacyPreference["completed_disclosure_level"],
                      })
                    }
                    className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-xs"
                  >
                    <option value="NONE">NONE</option>
                    <option value="STATUS_ONLY">STATUS_ONLY</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs text-slate-400">
                  Location Retention Window (hours)
                </label>
                <input
                  type="number"
                  min={1}
                  max={720}
                  value={prefs.location_retention_hours}
                  onChange={(e) =>
                    setPrefs({ ...prefs, location_retention_hours: Number(e.target.value) })
                  }
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
                />
              </div>

              <div className="flex flex-wrap gap-3">
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#16D9D2] px-4 py-2 text-xs font-bold text-[#050B18] transition hover:brightness-110"
                >
                  <Save className="h-3.5 w-3.5" />
                  {saving ? "Saving..." : "Save Privacy Policy"}
                </button>
                <button
                  type="button"
                  onClick={handlePurgeOld}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-500/25"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Purge Expired GPS History
                </button>
              </div>
            </form>
          )}

          <div className="nirvaa-card rounded-2xl p-6 space-y-3 lg:col-span-6">
            <h2 className="text-sm font-semibold text-white">Location Access Audit Log</h2>
            {logs.length === 0 ? (
              <p className="text-xs text-slate-400">
                No third-party or temporary-link location access attempts recorded yet.
              </p>
            ) : (
              <div className="max-h-[480px] overflow-y-auto space-y-2 pr-1">
                {logs.map((l) => (
                  <div
                    key={l.id}
                    className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[#16D9D2]">
                        {l.access_channel} → {l.disclosure_applied}
                      </span>
                      <span className="text-[10px] text-slate-500">
                        {new Date(l.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="mt-1 text-slate-400">
                      State: {l.disclosure_state} • {l.decision_reason}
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
