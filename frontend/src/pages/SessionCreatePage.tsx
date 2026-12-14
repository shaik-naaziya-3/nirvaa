import React, { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MapPin, Play, Route } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { SafetyMap } from "../components/map/SafetyMap";
import { nirvaaApi } from "../api/nirvaaApi";

const PRESET_CORRIDORS = [
  {
    name: "Indiranagar Metro → Koramangala 4th Block",
    originLabel: "Indiranagar Metro Station",
    destLabel: "Koramangala 4th Block",
    meetupLabel: "Cafe Meetup Point",
    origin: [12.9784, 77.6408] as [number, number],
    dest: [12.9352, 77.6245] as [number, number],
  },
  {
    name: "Connaught Place → Hauz Khas Village",
    originLabel: "Connaught Place Gate 4",
    destLabel: "Hauz Khas Village",
    meetupLabel: "Evening Dinner Meetup",
    origin: [28.6315, 77.2167] as [number, number],
    dest: [28.5535, 77.1942] as [number, number],
  },
];

function interpolateRoute(
  a: [number, number],
  b: [number, number],
  steps = 8
): [number, number][] {
  const pts: [number, number][] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    pts.push([
      Number((a[0] + (b[0] - a[0]) * t).toFixed(6)),
      Number((a[1] + (b[1] - a[1]) * t).toFixed(6)),
    ]);
  }
  return pts;
}

export const SessionCreatePage: React.FC = () => {
  const navigate = useNavigate();
  const [title, setTitle] = useState("Evening Commute & Meetup");
  const [originLabel, setOriginLabel] = useState(PRESET_CORRIDORS[0].originLabel);
  const [destLabel, setDestLabel] = useState(PRESET_CORRIDORS[0].destLabel);
  const [meetupLabel, setMeetupLabel] = useState(PRESET_CORRIDORS[0].meetupLabel);
  const [origin, setOrigin] = useState<[number, number]>(PRESET_CORRIDORS[0].origin);
  const [dest, setDest] = useState<[number, number]>(PRESET_CORRIDORS[0].dest);
  const [pickTarget, setPickTarget] = useState<"origin" | "dest">("dest");
  const [expectedDuration, setExpectedDuration] = useState(30);
  const [checkinInterval, setCheckinInterval] = useState(10);
  const [startImmediately, setStartImmediately] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const plannedRoute = useMemo(() => interpolateRoute(origin, dest, 10), [origin, dest]);

  const handlePreset = (idx: number) => {
    const p = PRESET_CORRIDORS[idx];
    setOriginLabel(p.originLabel);
    setDestLabel(p.destLabel);
    setMeetupLabel(p.meetupLabel);
    setOrigin(p.origin);
    setDest(p.dest);
  };

  const handleMapClick = (lat: number, lng: number) => {
    if (pickTarget === "origin") {
      setOrigin([lat, lng]);
    } else {
      setDest([lat, lng]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const created = await nirvaaApi.createSession({
        title,
        origin_label: originLabel,
        destination_label: destLabel,
        meetup_label: meetupLabel || undefined,
        origin_lat: origin[0],
        origin_lng: origin[1],
        destination_lat: dest[0],
        destination_lng: dest[1],
        planned_route: plannedRoute,
        expected_duration_minutes: expectedDuration,
        checkin_interval_minutes: checkinInterval,
        is_simulation_session: true,
      });
      if (startImmediately) {
        await nirvaaApi.transitionSession(created.id, {
          action: "START",
          reason: "Started immediately upon creation",
        });
      }
      navigate(`/sessions/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create session");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#16D9D2]">
            Journey Configuration
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Create Safety Session
          </h1>
          <p className="mt-0.5 text-sm text-slate-400">
            Configure your corridor, meetup checkpoint, and check-in cadence. Click the map to
            fine-tune origin or destination coordinates.
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleSubmit}
            className="nirvaa-card rounded-2xl p-6 space-y-4 lg:col-span-5"
          >
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-slate-300">
                <Route className="h-3.5 w-3.5 text-[#16D9D2]" /> Preset Corridor
              </label>
              <div className="mt-2 flex flex-wrap gap-2">
                {PRESET_CORRIDORS.map((p, idx) => (
                  <button
                    key={p.name}
                    type="button"
                    onClick={() => handlePreset(idx)}
                    className="rounded-lg border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-2.5 py-1.5 text-xs font-medium text-[#16D9D2] transition hover:bg-[#16D9D2]/20"
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300">Session Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300">Origin Label</label>
                <input
                  type="text"
                  required
                  value={originLabel}
                  onChange={(e) => setOriginLabel(e.target.value)}
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Destination Label
                </label>
                <input
                  type="text"
                  required
                  value={destLabel}
                  onChange={(e) => setDestLabel(e.target.value)}
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300">Meetup Label</label>
              <input
                type="text"
                value={meetupLabel}
                onChange={(e) => setMeetupLabel(e.target.value)}
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Expected Duration (min)
                </label>
                <input
                  type="number"
                  min={5}
                  max={720}
                  value={expectedDuration}
                  onChange={(e) => setExpectedDuration(Number(e.target.value))}
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Check-in Interval (min)
                </label>
                <input
                  type="number"
                  min={1}
                  max={120}
                  value={checkinInterval}
                  onChange={(e) => setCheckinInterval(Number(e.target.value))}
                  className="nirvaa-input mt-1.5 w-full rounded-xl px-3 py-2 text-sm"
                />
              </div>
            </div>

            <label className="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-[#050B18]/70 px-3.5 py-2.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={startImmediately}
                onChange={(e) => setStartImmediately(e.target.checked)}
                className="rounded border-slate-600 bg-slate-900 accent-[#16D9D2]"
              />
              Start TRAVEL stage immediately upon creation
            </label>

            {error && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-950/60 px-3.5 py-2.5 text-xs text-rose-200">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[#16D9D2] py-2.5 text-sm font-bold text-[#050B18] shadow-lg shadow-[#16D9D2]/15 transition hover:brightness-110 disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {submitting ? "Creating Session..." : "Create & Launch Session"}
            </button>
          </form>

          <div className="nirvaa-card rounded-2xl p-5 lg:col-span-7 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <MapPin className="h-4 w-4 text-[#16D9D2]" />
                Route Corridor Planner (OpenStreetMap)
              </div>
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="text-slate-400">Click map to move:</span>
                <button
                  type="button"
                  onClick={() => setPickTarget("origin")}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition ${
                    pickTarget === "origin"
                      ? "bg-[#16D9D2] text-[#050B18]"
                      : "border border-slate-700 bg-[#050B18] text-slate-300"
                  }`}
                >
                  Origin ({origin[0].toFixed(4)}, {origin[1].toFixed(4)})
                </button>
                <button
                  type="button"
                  onClick={() => setPickTarget("dest")}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition ${
                    pickTarget === "dest"
                      ? "bg-[#8875FF] text-white"
                      : "border border-slate-700 bg-[#050B18] text-slate-300"
                  }`}
                >
                  Destination ({dest[0].toFixed(4)}, {dest[1].toFixed(4)})
                </button>
              </div>
            </div>
            <SafetyMap
              center={origin}
              origin={origin}
              destination={dest}
              plannedRoute={plannedRoute}
              onMapClick={handleMapClick}
              heightClass="h-[440px]"
            />
          </div>
        </div>
      </div>
    </Layout>
  );
};
