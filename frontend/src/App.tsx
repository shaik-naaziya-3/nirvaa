import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { PassengerDashboardPage } from "./pages/PassengerDashboardPage";
import { SessionCreatePage } from "./pages/SessionCreatePage";
import { LiveSafetyDashboardPage } from "./pages/LiveSafetyDashboardPage";
import { GpsSimulatorPage } from "./pages/GpsSimulatorPage";
import { AiRiskDashboardPage } from "./pages/AiRiskDashboardPage";
import { TrustedContactDashboardPage } from "./pages/TrustedContactDashboardPage";
import { IncidentHistoryPage } from "./pages/IncidentHistoryPage";
import { PrivacySettingsPage } from "./pages/PrivacySettingsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { TemporarySharePage } from "./pages/TemporarySharePage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#050B18] flex flex-col items-center justify-center gap-3 text-sm text-slate-300">
        <div className="h-9 w-9 animate-spin rounded-full border-2 border-[#16D9D2]/25 border-t-[#16D9D2]" />
        <span className="tracking-wide text-xs uppercase text-[#16D9D2]">
          Verifying NIRVAA session...
        </span>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/auth" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/share/:token" element={<TemporarySharePage />} />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <PassengerDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/sessions/new"
            element={
              <ProtectedRoute>
                <SessionCreatePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/sessions/:sessionId"
            element={
              <ProtectedRoute>
                <LiveSafetyDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/simulator"
            element={
              <ProtectedRoute>
                <GpsSimulatorPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/risk-analysis"
            element={
              <ProtectedRoute>
                <AiRiskDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/trusted-contacts"
            element={
              <ProtectedRoute>
                <TrustedContactDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/incidents"
            element={
              <ProtectedRoute>
                <IncidentHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/privacy"
            element={
              <ProtectedRoute>
                <PrivacySettingsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <ProfilePage />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
