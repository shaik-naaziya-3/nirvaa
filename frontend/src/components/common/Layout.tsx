import React, { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BellOff,
  Compass,
  History,
  LayoutDashboard,
  Lock,
  LogOut,
  MapPin,
  Menu,
  PlusCircle,
  ShieldAlert,
  ShieldCheck,
  User as UserIcon,
  Users,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { nirvaaApi } from "../../api/nirvaaApi";
import {
  enqueueOfflineEvent,
  flushOfflineQueueWithBackoff,
  loadOfflineQueue,
} from "../../services/offlineQueue";

interface LayoutProps {
  children: React.ReactNode;
  activeSessionId?: string | null;
}

const NAV_ITEMS = [
  { to: "/dashboard", label: "Passenger", icon: LayoutDashboard },
  { to: "/sessions/new", label: "New Session", icon: PlusCircle },
  { to: "/simulator", label: "Map & GPS Sim", icon: Compass },
  { to: "/risk-analysis", label: "AI Risk", icon: Activity },
  { to: "/trusted-contacts", label: "Trusted Contacts", icon: Users },
  { to: "/incidents", label: "Incidents", icon: History },
  { to: "/privacy", label: "Privacy", icon: Lock },
  { to: "/profile", label: "Profile", icon: UserIcon },
];

export const Layout: React.FC<LayoutProps> = ({ children, activeSessionId }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [sosFeedback, setSosFeedback] = useState<string | null>(null);
  const [sosBusy, setSosBusy] = useState(false);
  const [offlineCount, setOfflineCount] = useState<number>(
    () => loadOfflineQueue().filter((e) => e.status !== "delivered").length
  );

  const refreshQueueCount = () => {
    setOfflineCount(loadOfflineQueue().filter((e) => e.status !== "delivered").length);
  };

  const handleEmergencyTrigger = async (isDiscreet: boolean) => {
    setSosBusy(true);
    setSosFeedback(null);
    const triggerType = isDiscreet ? "DISCREET_DISTRESS" : "MANUAL_SOS";
    try {
      const incident = await nirvaaApi.triggerSos({
        session_id: activeSessionId || null,
        trigger_type: triggerType,
        is_discreet: isDiscreet,
        is_simulated_location: true,
        notes: isDiscreet
          ? "Discreet distress triggered from persistent safety bar"
          : "Manual SOS triggered from persistent safety bar",
      });
      setSosFeedback(
        isDiscreet
          ? `Silent distress recorded (${incident.id.slice(0, 8)}). Trusted contacts notified in-app.`
          : `SOS Activated (${incident.id.slice(0, 8)}). ML-independent emergency path active. External SMS/dispatch gateways are simulated.`
      );
    } catch {
      enqueueOfflineEvent("SOS", activeSessionId || null, {
        trigger_type: triggerType,
        is_discreet: isDiscreet,
        is_simulated_location: true,
        notes: "Queued while offline",
      });
      refreshQueueCount();
      setSosFeedback(
        "Network unavailable — SOS queued locally with original timestamp and will sync automatically when connectivity returns."
      );
    } finally {
      setSosBusy(false);
    }
  };

  const handleSyncOffline = async () => {
    try {
      const res = await flushOfflineQueueWithBackoff();
      refreshQueueCount();
      if (res) {
        setSosFeedback(
          `Offline queue synced: ${res.delivered_count} delivered, ${res.duplicate_count} duplicate, ${res.failed_count} failed.`
        );
      }
    } catch {
      refreshQueueCount();
      setSosFeedback("Sync failed; events remain queued locally for retry.");
    }
  };

  return (
    <div className="min-h-screen bg-[#050B18] text-slate-100 flex flex-col selection:bg-[#16D9D2]/30 selection:text-white">
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-x-0 top-0 h-72 bg-[radial-gradient(ellipse_at_top,_rgba(22,217,210,0.08),_rgba(136,117,255,0.04)_45%,_transparent_75%)]"
      />

      {/* Top Command Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#050B18]/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-xl border border-slate-800 bg-[#0D1729] p-2 text-slate-300 hover:border-[#16D9D2]/40 hover:text-white lg:hidden"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
            <Link to="/dashboard" className="group flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#16D9D2] to-[#8875FF] shadow-md shadow-[#16D9D2]/15 transition group-hover:scale-105">
                <ShieldCheck className="h-5 w-5 text-[#050B18]" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold tracking-[0.14em] text-white">NIRVAA</span>
                  <span className="hidden rounded-full border border-[#16D9D2]/30 bg-[#16D9D2]/10 px-2 py-0.5 text-[10px] font-semibold text-[#16D9D2] sm:inline-block">
                    SAFETY OS
                  </span>
                </div>
                <div className="hidden text-[11px] text-slate-400 sm:block">
                  Your Journey. Your Privacy. Your Safety.
                </div>
              </div>
            </Link>
          </div>

          <div className="flex items-center gap-2 sm:gap-2.5">
            {offlineCount > 0 ? (
              <button
                type="button"
                onClick={handleSyncOffline}
                className="flex items-center gap-1.5 rounded-xl border border-amber-400/40 bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-200 transition hover:bg-amber-500/25"
                title="Sync queued offline events"
              >
                <WifiOff className="h-3.5 w-3.5" />
                <span>{offlineCount} Queued</span>
              </button>
            ) : (
              <span className="hidden items-center gap-1.5 rounded-xl border border-[#16D9D2]/25 bg-[#0D1729] px-2.5 py-1.5 text-xs font-medium text-[#16D9D2] sm:flex">
                <Wifi className="h-3.5 w-3.5" />
                <span>Connected</span>
              </span>
            )}

            <button
              type="button"
              disabled={sosBusy}
              onClick={() => handleEmergencyTrigger(true)}
              className="flex items-center gap-1.5 rounded-xl border border-[#8875FF]/40 bg-[#8875FF]/15 px-3 py-1.5 text-xs font-semibold text-violet-200 transition hover:bg-[#8875FF]/25 disabled:opacity-50"
              title="Trigger discreet silent distress alert"
            >
              <BellOff className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Discreet</span>
            </button>

            <button
              type="button"
              disabled={sosBusy}
              onClick={() => handleEmergencyTrigger(false)}
              className="flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-1.5 text-xs font-bold text-white shadow-md shadow-rose-950/60 transition hover:bg-rose-500 active:scale-95 disabled:opacity-50"
              title="Trigger immediate ML-independent SOS"
            >
              <ShieldAlert className="h-4 w-4" />
              <span>SOS</span>
            </button>

            {user && (
              <button
                type="button"
                onClick={() => {
                  logout();
                  navigate("/auth");
                }}
                className="flex items-center gap-1.5 rounded-xl border border-slate-800 bg-[#0D1729] px-2.5 py-1.5 text-xs text-slate-300 transition hover:border-slate-700 hover:text-white"
                title={`Sign out (${user.full_name})`}
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden md:inline">{user.full_name.split(" ")[0]}</span>
              </button>
            )}
          </div>
        </div>

        {/* Desktop Sub-Nav */}
        <nav className="hidden border-t border-slate-800/70 bg-[#081020]/90 lg:block">
          <div className="mx-auto flex max-w-7xl items-center gap-1 px-4 py-2 overflow-x-auto">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium whitespace-nowrap transition ${
                      isActive
                        ? "bg-[#16D9D2]/15 text-[#16D9D2] border border-[#16D9D2]/30"
                        : "text-slate-400 hover:bg-[#0D1729] hover:text-slate-100 border border-transparent"
                    }`
                  }
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </NavLink>
              );
            })}
            {activeSessionId && (
              <NavLink
                to={`/sessions/${activeSessionId}`}
                className={({ isActive }) =>
                  `ml-auto flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold whitespace-nowrap transition ${
                    isActive
                      ? "bg-[#8875FF]/20 text-violet-200 border border-[#8875FF]/40"
                      : "border border-[#16D9D2]/25 bg-[#16D9D2]/10 text-[#16D9D2] hover:bg-[#16D9D2]/20"
                  }`
                }
              >
                <MapPin className="h-3.5 w-3.5" />
                Live Session
              </NavLink>
            )}
          </div>
        </nav>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <nav className="border-t border-slate-800 bg-[#0D1729] px-4 py-3 lg:hidden">
            <div className="grid grid-cols-2 gap-2">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition ${
                        isActive
                          ? "bg-[#16D9D2]/15 text-[#16D9D2] border border-[#16D9D2]/30"
                          : "bg-[#050B18]/70 text-slate-300 border border-slate-800"
                      }`
                    }
                  >
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </NavLink>
                );
              })}
            </div>
          </nav>
        )}
      </header>

      {sosFeedback && (
        <div className="relative z-20 border-b border-rose-500/40 bg-rose-950/70 px-4 py-2.5 text-xs text-rose-100 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />
              <span>{sosFeedback}</span>
            </div>
            <button
              type="button"
              onClick={() => setSosFeedback(null)}
              className="rounded-lg border border-rose-400/30 px-2 py-0.5 text-[11px] font-medium text-rose-200 hover:bg-rose-500/20"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <main className="relative z-10 mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 nirvaa-page-enter">
        {children}
      </main>
    </div>
  );
};
