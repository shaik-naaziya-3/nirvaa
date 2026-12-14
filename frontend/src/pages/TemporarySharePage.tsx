import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Lock, ShieldCheck } from "lucide-react";
import { SafetyMap } from "../components/map/SafetyMap";
import { nirvaaApi } from "../api/nirvaaApi";
import type { SafetySession } from "../types/nirvaa";

export const TemporarySharePage: React.FC = () => {
  const { token } = useParams<{ token: string }>();
  const [data, setData] = useState<{
    session: SafetySession;
    disclosure_applied: string;
    disclosure_reason: string;
    latest_location: {
      latitude: number | null;
      longitude: number | null;
      is_simulated: boolean;
      recorded_at: string;
    } | null;
    risk_summary: {
      risk_score: number;
      risk_category: string;
      created_at: string;
    } | null;
    token_expires_at: string;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    void nirvaaApi
      .viewTemporaryShare(token)
      .then(setData)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Temporary link is invalid or expired")
      );
  }, [token]);

  return (
    <div className="min-h-screen bg-[#050B18] px-4 py-10 text-slate-100">
      <div className="mx-auto max-w-3xl space-y-6 nirvaa-page-enter">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#16D9D2] to-[#8875FF]">
              <ShieldCheck className="h-5 w-5 text-[#050B18]" />
            </div>
            <span className="text-lg font-bold tracking-wide text-white">
              NIRVAA Temporary Safety Share
            </span>
          </div>
          <Link to="/" className="text-xs font-medium text-[#16D9D2] hover:underline">
            NIRVAA Home
          </Link>
        </div>

        {error ? (
          <div className="nirvaa-card rounded-2xl p-6 border-rose-500/40 text-sm text-rose-200">
            <div className="flex items-center gap-2 font-semibold">
              <Lock className="h-4 w-4" /> Access Denied / Unavailable
            </div>
            <p className="mt-2 text-xs text-slate-300">{error}</p>
          </div>
        ) : !data ? (
          <div className="nirvaa-card rounded-2xl p-6 flex items-center gap-3 text-sm text-slate-300">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-[#16D9D2]/30 border-t-[#16D9D2]" />
            Verifying temporary safety token...
          </div>
        ) : (
          <div className="nirvaa-card rounded-2xl p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h1 className="text-xl font-bold text-white">{data.session.title}</h1>
                <div className="text-xs text-slate-400">
                  {data.session.origin_label} → {data.session.destination_label}
                </div>
              </div>
              <span className="rounded-full border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-3 py-1 text-xs font-semibold text-[#16D9D2]">
                Disclosure: {data.disclosure_applied}
              </span>
            </div>

            <div className="grid gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3.5">
                <div className="text-slate-400">Journey Stage</div>
                <div className="mt-1 font-bold text-white">{data.session.journey_stage}</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3.5">
                <div className="text-slate-400">Lifecycle Status</div>
                <div className="mt-1 font-bold text-[#16D9D2]">
                  {data.session.lifecycle_status}
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-3.5">
                <div className="text-slate-400">Risk Summary</div>
                <div className="mt-1 font-bold text-white">
                  {data.risk_summary
                    ? `${data.risk_summary.risk_score}/100 (${data.risk_summary.risk_category})`
                    : "Normal"}
                </div>
              </div>
            </div>

            <div className="text-xs text-slate-400">
              Policy note: {data.disclosure_reason} • Link expires{" "}
              {new Date(data.token_expires_at).toLocaleString()}
            </div>

            {data.latest_location?.latitude != null && data.latest_location?.longitude != null ? (
              <SafetyMap
                center={[data.latest_location.latitude, data.latest_location.longitude]}
                currentLocation={[data.latest_location.latitude, data.latest_location.longitude]}
                isSimulated={data.latest_location.is_simulated}
                heightClass="h-72"
              />
            ) : (
              <div className="rounded-xl border border-slate-800 bg-[#050B18]/70 p-4 text-xs text-slate-300">
                Coordinates are withheld under the passenger&apos;s{" "}
                <strong>{data.disclosure_applied}</strong> privacy setting for{" "}
                <strong>{data.session.disclosure_state}</strong> state.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
