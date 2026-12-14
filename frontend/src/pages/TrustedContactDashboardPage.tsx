import React, { useCallback, useEffect, useState } from "react";
import { Check, ShieldAlert, UserPlus, X } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { SafetyMap } from "../components/map/SafetyMap";
import { nirvaaApi } from "../api/nirvaaApi";
import type {
  EmergencyContact,
  GpsEvent,
  IncidentEvent,
  SafetySession,
  TrustedRelationship,
} from "../types/nirvaa";

export const TrustedContactDashboardPage: React.FC = () => {
  const [contacts, setContacts] = useState<EmergencyContact[]>([]);
  const [invitations, setInvitations] = useState<TrustedRelationship[]>([]);
  const [sharedSessions, setSharedSessions] = useState<SafetySession[]>([]);
  const [incidents, setIncidents] = useState<IncidentEvent[]>([]);
  const [selectedShared, setSelectedShared] = useState<SafetySession | null>(null);
  const [sharedGps, setSharedGps] = useState<GpsEvent[]>([]);

  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [relationship, setRelationship] = useState("Trusted Friend");
  const [canLocation, setCanLocation] = useState(true);
  const [canSos, setCanSos] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const [c, inv, shared, inc] = await Promise.all([
        nirvaaApi.listContacts(),
        nirvaaApi.listInvitations(),
        nirvaaApi.listSharedSessions(),
        nirvaaApi.listIncidents(),
      ]);
      setContacts(c);
      setInvitations(inv);
      setSharedSessions(shared);
      setIncidents(inc);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load trusted contacts");
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await nirvaaApi.inviteContact({
        contact_name: contactName,
        contact_email: contactEmail,
        contact_phone: contactPhone || undefined,
        relationship_label: relationship,
        can_view_live_location: canLocation,
        can_receive_sos: canSos,
        priority_order: contacts.length + 1,
      });
      setContactName("");
      setContactEmail("");
      setContactPhone("");
      setMessage("Trusted contact invitation sent.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to invite contact");
    }
  };

  const handleInspectShared = async (sess: SafetySession) => {
    setSelectedShared(sess);
    try {
      const events = await nirvaaApi.listGpsEvents(sess.id);
      setSharedGps(events);
    } catch {
      setSharedGps([]);
    }
  };

  const latestSharedGps = [...sharedGps]
    .reverse()
    .find((g) => g.latitude !== null && g.longitude !== null);

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#16D9D2]">
            Guardian Network
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">
            Trusted Contact Dashboard
          </h1>
          <p className="mt-0.5 text-sm text-slate-400">
            Manage consent-based invitations and monitor authorized journeys under strict
            backend-enforced disclosure rules.
          </p>
        </div>

        {message && (
          <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/50 px-4 py-2.5 text-xs text-emerald-200">
            {message}
          </div>
        )}
        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-950/50 px-4 py-2.5 text-xs text-rose-200">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleInvite}
            className="nirvaa-card rounded-2xl p-6 space-y-3.5 lg:col-span-5"
          >
            <div className="flex items-center gap-2 text-sm font-semibold text-white">
              <UserPlus className="h-4 w-4 text-[#16D9D2]" />
              Invite Emergency / Trusted Contact
            </div>
            <input
              type="text"
              required
              placeholder="Contact Name"
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
              className="nirvaa-input w-full rounded-xl px-3.5 py-2.5 text-sm"
            />
            <input
              type="email"
              required
              placeholder="Contact Email (matches their NIRVAA account)"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              className="nirvaa-input w-full rounded-xl px-3.5 py-2.5 text-sm"
            />
            <div className="grid grid-cols-2 gap-2.5">
              <input
                type="text"
                placeholder="Phone (Optional)"
                value={contactPhone}
                onChange={(e) => setContactPhone(e.target.value)}
                className="nirvaa-input w-full rounded-xl px-3 py-2 text-sm"
              />
              <input
                type="text"
                required
                placeholder="Relationship"
                value={relationship}
                onChange={(e) => setRelationship(e.target.value)}
                className="nirvaa-input w-full rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-wrap gap-4 pt-1 text-xs text-slate-300">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={canLocation}
                  onChange={(e) => setCanLocation(e.target.checked)}
                  className="accent-[#16D9D2]"
                />
                Allow policy-governed location view
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={canSos}
                  onChange={(e) => setCanSos(e.target.checked)}
                  className="accent-[#16D9D2]"
                />
                Receive SOS alerts
              </label>
            </div>
            <button
              type="submit"
              className="w-full rounded-xl bg-[#16D9D2] py-2.5 text-xs font-bold text-[#050B18] transition hover:brightness-110"
            >
              Send Invitation
            </button>
          </form>

          <div className="space-y-5 lg:col-span-7">
            <div className="nirvaa-card rounded-2xl p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white">My Trusted Contacts</h2>
              {contacts.length === 0 ? (
                <p className="text-xs text-slate-400">No trusted contacts configured yet.</p>
              ) : (
                <div className="space-y-2">
                  {contacts.map((c) => (
                    <div
                      key={c.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-[#050B18]/70 px-3.5 py-2.5 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-white">
                          {c.contact_name}{" "}
                          <span className="text-slate-400">({c.relationship_label})</span>
                        </div>
                        <div className="text-slate-400">
                          {c.contact_email} • Status:{" "}
                          <strong className="text-[#16D9D2]">{c.invitation_status}</strong>
                        </div>
                      </div>
                      {c.invitation_status !== "REVOKED" && (
                        <button
                          type="button"
                          onClick={() => void nirvaaApi.revokeContact(c.id).then(loadAll)}
                          className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-2.5 py-1 font-semibold text-rose-200 hover:bg-rose-500/35"
                        >
                          <X className="h-3.5 w-3.5" /> Revoke
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="nirvaa-card rounded-2xl p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white">
                Invitations Sent to Me (Guardian Role)
              </h2>
              {invitations.length === 0 ? (
                <p className="text-xs text-slate-400">No incoming trusted-contact invitations.</p>
              ) : (
                <div className="space-y-2">
                  {invitations.map((inv) => (
                    <div
                      key={inv.contact_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-[#050B18]/70 px-3.5 py-2.5 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-white">{inv.owner_name}</div>
                        <div className="text-slate-400">
                          {inv.owner_email} • {inv.relationship_label} •{" "}
                          <strong className="text-[#16D9D2]">{inv.invitation_status}</strong>
                        </div>
                      </div>
                      {inv.invitation_status === "PENDING" && (
                        <button
                          type="button"
                          onClick={() =>
                            void nirvaaApi.acceptInvitation(inv.contact_id).then(loadAll)
                          }
                          className="inline-flex items-center gap-1 rounded-lg bg-[#16D9D2] px-3 py-1 font-bold text-[#050B18]"
                        >
                          <Check className="h-3.5 w-3.5" /> Accept
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <div className="nirvaa-card rounded-2xl p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white">Authorized Shared Sessions</h2>
            {sharedSessions.length === 0 ? (
              <p className="text-xs text-slate-400">
                No shared sessions are currently visible under your passengers&apos; privacy
                policies.
              </p>
            ) : (
              <div className="space-y-2">
                {sharedSessions.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => void handleInspectShared(s)}
                    className="w-full text-left rounded-xl border border-slate-800 bg-[#050B18]/70 p-3 text-xs transition hover:border-[#16D9D2]/45"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{s.title}</span>
                      <span className="rounded border border-slate-700 bg-[#0D1729] px-2 py-0.5 text-[#16D9D2]">
                        {s.lifecycle_status} ({s.disclosure_applied})
                      </span>
                    </div>
                    <div className="mt-1 text-slate-400">
                      Stage: {s.journey_stage} • {s.origin_label} → {s.destination_label}
                    </div>
                  </button>
                ))}
              </div>
            )}

            {selectedShared && (
              <div className="mt-4 space-y-2">
                <div className="text-xs font-semibold text-[#16D9D2]">
                  Authorized View ({selectedShared.disclosure_applied})
                </div>
                {latestSharedGps?.latitude != null && latestSharedGps?.longitude != null ? (
                  <SafetyMap
                    center={[latestSharedGps.latitude, latestSharedGps.longitude]}
                    currentLocation={[latestSharedGps.latitude, latestSharedGps.longitude]}
                    isSimulated={latestSharedGps.is_simulated}
                    heightClass="h-56"
                  />
                ) : (
                  <div className="rounded-xl border border-slate-800 bg-[#050B18]/80 p-3.5 text-xs text-slate-400">
                    Exact coordinates are withheld under the passenger&apos;s{" "}
                    <strong className="text-white">{selectedShared.disclosure_applied}</strong>{" "}
                    privacy policy for{" "}
                    <strong className="text-[#8875FF]">{selectedShared.disclosure_state}</strong>{" "}
                    state.
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="nirvaa-card rounded-2xl p-5 space-y-3">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              Emergency Alerts Requiring Action
            </h2>
            {incidents.filter((i) => i.status === "ACTIVE" || i.status === "ACKNOWLEDGED").length ===
            0 ? (
              <p className="text-xs text-slate-400">No active emergency incidents.</p>
            ) : (
              <div className="space-y-2.5">
                {incidents
                  .filter((i) => i.status === "ACTIVE" || i.status === "ACKNOWLEDGED")
                  .map((inc) => (
                    <div
                      key={inc.id}
                      className="rounded-xl border border-rose-500/40 bg-rose-950/35 p-3.5 text-xs space-y-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-rose-200">
                          {inc.trigger_type} ({inc.status})
                        </span>
                        <span className="text-[10px] text-slate-300">
                          {new Date(inc.triggered_at).toLocaleString()}
                        </span>
                      </div>
                      {inc.triggered_lat != null && inc.triggered_lng != null && (
                        <div className="text-slate-200">
                          Location ({inc.disclosure_applied}): {inc.triggered_lat},{" "}
                          {inc.triggered_lng} {inc.is_simulated_location && "(Simulated)"}
                        </div>
                      )}
                      <div className="flex gap-2">
                        {inc.status === "ACTIVE" && (
                          <button
                            type="button"
                            onClick={() =>
                              void nirvaaApi.acknowledgeIncident(inc.id).then(loadAll)
                            }
                            className="rounded-lg bg-amber-400 px-3 py-1.5 font-bold text-[#050B18]"
                          >
                            Acknowledge Alert
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() =>
                            void nirvaaApi
                              .resolveIncident(inc.id, {
                                status: "RESOLVED",
                                resolution_notes: "Confirmed safe with passenger",
                              })
                              .then(loadAll)
                          }
                          className="rounded-lg bg-[#16D9D2] px-3 py-1.5 font-bold text-[#050B18]"
                        >
                          Mark Resolved
                        </button>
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
