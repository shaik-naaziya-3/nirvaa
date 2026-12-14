import { apiRequest } from "./client";
import type {
  AccessLog,
  EmergencyContact,
  GpsEvent,
  GpsIngestResult,
  IncidentEvent,
  MlModelInfo,
  NearbyAssistanceResponse,
  NotificationEvent,
  PrivacyPreference,
  RiskAssessment,
  SafetySession,
  SessionTransition,
  TemporaryAccessToken,
  TemporaryAccessTokenCreated,
  TokenResponse,
  TrustedRelationship,
  User,
} from "../types/nirvaa";

export const nirvaaApi = {
  // Auth & Profile
  register: (body: {
    email: string;
    full_name: string;
    password: string;
    phone_number?: string;
    role?: string;
    home_city?: string;
  }) =>
    apiRequest<TokenResponse>(
      "/auth/register",
      { method: "POST", body: JSON.stringify(body) },
      false
    ),

  login: (body: { email: string; password: string }) =>
    apiRequest<TokenResponse>(
      "/auth/login",
      { method: "POST", body: JSON.stringify(body) },
      false
    ),

  me: () => apiRequest<User>("/auth/me"),

  updateProfile: (body: {
    full_name?: string;
    phone_number?: string;
    home_city?: string;
    role?: string;
  }) =>
    apiRequest<User>("/auth/me", { method: "PATCH", body: JSON.stringify(body) }),

  // Contacts
  listContacts: () => apiRequest<EmergencyContact[]>("/contacts"),
  inviteContact: (body: {
    contact_name: string;
    contact_email: string;
    contact_phone?: string;
    relationship_label: string;
    can_view_live_location: boolean;
    can_receive_sos: boolean;
    priority_order: number;
  }) =>
    apiRequest<EmergencyContact>("/contacts", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateContact: (id: string, body: Partial<EmergencyContact>) =>
    apiRequest<EmergencyContact>(`/contacts/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  revokeContact: (id: string) =>
    apiRequest<EmergencyContact>(`/contacts/${id}`, { method: "DELETE" }),
  listInvitations: () => apiRequest<TrustedRelationship[]>("/contacts/invitations"),
  acceptInvitation: (id: string) =>
    apiRequest<EmergencyContact>(`/contacts/${id}/accept`, { method: "POST" }),

  // Sessions
  createSession: (body: {
    title: string;
    origin_label: string;
    destination_label: string;
    meetup_label?: string;
    origin_lat: number;
    origin_lng: number;
    destination_lat: number;
    destination_lng: number;
    planned_route: [number, number][];
    expected_duration_minutes: number;
    checkin_interval_minutes: number;
    is_simulation_session: boolean;
  }) =>
    apiRequest<SafetySession>("/sessions", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listSessions: () => apiRequest<SafetySession[]>("/sessions"),
  listSharedSessions: () => apiRequest<SafetySession[]>("/sessions/shared-with-me"),
  getSession: (id: string) => apiRequest<SafetySession>(`/sessions/${id}`),
  transitionSession: (
    id: string,
    body: { action: string; target_stage?: string; reason?: string }
  ) =>
    apiRequest<SafetySession>(`/sessions/${id}/transition`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listTransitions: (id: string) =>
    apiRequest<SessionTransition[]>(`/sessions/${id}/transitions`),

  // GPS & Risk
  submitGps: (
    sessionId: string,
    body: {
      client_event_id: string;
      latitude: number | null;
      longitude: number | null;
      accuracy_m: number | null;
      speed_mps: number;
      heading_deg: number;
      gps_available: boolean;
      connectivity_status: "ONLINE" | "OFFLINE_QUEUED";
      is_simulated: boolean;
      source: "SIMULATOR" | "DEVICE" | "OFFLINE_SYNC";
      recorded_at: string;
    }
  ) =>
    apiRequest<GpsIngestResult>(`/sessions/${sessionId}/gps`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listGpsEvents: (sessionId: string) =>
    apiRequest<GpsEvent[]>(`/sessions/${sessionId}/gps`),
  listRiskAssessments: (sessionId: string) =>
    apiRequest<RiskAssessment[]>(`/sessions/${sessionId}/risk`),
  getModelInfo: () => apiRequest<MlModelInfo>("/sessions/risk/model-info"),

  // Emergency & Notifications
  triggerSos: (body: {
    session_id?: string | null;
    client_event_id?: string;
    trigger_type: "MANUAL_SOS" | "DISCREET_DISTRESS";
    is_discreet: boolean;
    latitude?: number | null;
    longitude?: number | null;
    is_simulated_location?: boolean;
    notes?: string;
  }) =>
    apiRequest<IncidentEvent>("/emergencies/sos", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listIncidents: () => apiRequest<IncidentEvent[]>("/emergencies"),
  acknowledgeIncident: (id: string) =>
    apiRequest<IncidentEvent>(`/emergencies/${id}/acknowledge`, { method: "POST" }),
  resolveIncident: (
    id: string,
    body: { status: "RESOLVED" | "FALSE_ALARM"; resolution_notes?: string }
  ) =>
    apiRequest<IncidentEvent>(`/emergencies/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listNotifications: () => apiRequest<NotificationEvent[]>("/notifications"),
  markNotificationsDelivered: () =>
    apiRequest<{ marked_delivered: number }>("/notifications/mark-delivered", {
      method: "POST",
    }),

  // Privacy & Temporary Links
  getPrivacy: () => apiRequest<PrivacyPreference>("/privacy/preferences"),
  updatePrivacy: (body: Partial<PrivacyPreference>) =>
    apiRequest<PrivacyPreference>("/privacy/preferences", {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  listAccessLogs: () => apiRequest<AccessLog[]>("/privacy/access-logs"),
  purgeLocations: (sessionId?: string) =>
    apiRequest<{ deleted_gps_events: number; message: string }>(
      sessionId
        ? `/privacy/purge-locations?session_id=${encodeURIComponent(sessionId)}`
        : "/privacy/purge-locations",
      { method: "POST" }
    ),
  createShareToken: (body: {
    session_id: string;
    label: string;
    expires_in_minutes: number;
    max_disclosure_level: string;
  }) =>
    apiRequest<TemporaryAccessTokenCreated>("/share-tokens", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listShareTokens: (sessionId?: string) =>
    apiRequest<TemporaryAccessToken[]>(
      sessionId
        ? `/share-tokens?session_id=${encodeURIComponent(sessionId)}`
        : "/share-tokens"
    ),
  revokeShareToken: (id: string) =>
    apiRequest<TemporaryAccessToken>(`/share-tokens/${id}/revoke`, {
      method: "POST",
    }),
  viewTemporaryShare: (rawToken: string) =>
    apiRequest<{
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
    }>(`/share/${encodeURIComponent(rawToken)}`, {}, false),

  // Nearby Assistance
  getNearbyAssistance: (lat: number, lng: number, radiusM = 2500) =>
    apiRequest<NearbyAssistanceResponse>(
      `/assistance/nearby?latitude=${lat}&longitude=${lng}&radius_m=${radiusM}`
    ),
};
