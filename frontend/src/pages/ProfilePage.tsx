import React, { useState } from "react";
import { Save, UserCheck } from "lucide-react";
import { Layout } from "../components/common/Layout";
import { useAuth } from "../context/AuthContext";
import { nirvaaApi } from "../api/nirvaaApi";
import type { UserRole } from "../types/nirvaa";

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone_number || "");
  const [homeCity, setHomeCity] = useState(user?.home_city || "");
  const [role, setRole] = useState<UserRole>(user?.role || "both");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    setError(null);
    try {
      await nirvaaApi.updateProfile({
        full_name: fullName,
        phone_number: phone,
        home_city: homeCity,
        role,
      });
      await refreshUser();
      setSavedMsg("Profile updated successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Profile update failed");
    }
  };

  return (
    <Layout>
      <div className="max-w-2xl space-y-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#16D9D2]">
            Identity &amp; Preferences
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white sm:text-3xl">User Profile</h1>
          <p className="mt-0.5 text-sm text-slate-400">
            Manage your account identity, contact phone, and NIRVAA platform role.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="nirvaa-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <UserCheck className="h-4 w-4 text-[#16D9D2]" />
            Account Information
          </div>

          <div>
            <label className="block text-xs text-slate-400">Email (Immutable)</label>
            <input
              type="text"
              disabled
              value={user?.email || ""}
              className="mt-1.5 w-full rounded-xl border border-slate-800 bg-[#050B18]/60 px-3.5 py-2 text-sm text-slate-400"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-300">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs text-slate-300">Phone Number</label>
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300">Home City</label>
              <input
                type="text"
                value={homeCity}
                onChange={(e) => setHomeCity(e.target.value)}
                className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-300">Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as UserRole)}
              className="nirvaa-input mt-1.5 w-full rounded-xl px-3.5 py-2 text-sm"
            >
              <option value="both">Passenger &amp; Trusted Contact</option>
              <option value="passenger">Passenger</option>
              <option value="trusted_contact">Trusted Contact</option>
            </select>
          </div>

          {savedMsg && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/50 px-3.5 py-2 text-xs text-emerald-200">
              {savedMsg}
            </div>
          )}
          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-950/50 px-3.5 py-2 text-xs text-rose-200">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-[#16D9D2] px-5 py-2.5 text-xs font-bold text-[#050B18] transition hover:brightness-110"
          >
            <Save className="h-3.5 w-3.5" />
            Save Changes
          </button>
        </form>
      </div>
    </Layout>
  );
};
