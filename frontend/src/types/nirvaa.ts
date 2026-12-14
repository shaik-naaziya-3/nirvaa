export type UserRole = "passenger" | "trusted_contact" | "both";

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone_number: string | null;
  role: UserRole;
  home_city: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export type JourneyStage = "TRAVEL" | "ARRIVAL" | "MEETUP" | "RETURN" | "COMPLETED";
export type LifecycleStatus =
  | "CREATED"
  | "ACTIVE"
  | "PAUSED"
  | "WARNING"
  | "EMERGENCY"
  | "COMPLETED"
  | "CANCELLED";
export type ConfirmationStatus = "NONE" | "PENDING" | "CONFIRMED" | "OVERDUE";
export type DisclosureState = "NORMAL" | "WARNING" | "EMERGENCY" | "COMPLETED";

export interface SafetySession {
  id: string;
  passenger_id: string;
  title: string;
  origin_label: string;
  destination_label: string;
  meetup_label: string | null;
  origin_lat: number | null;
  origin_lng: number | null;
  destination_lat: number | null;
  destination_lng: number | null;
  planned_route: [number, number][];
  expected_duration_minutes: number;
  checkin_interval_minutes: number;
  journey_stage: JourneyStage;
  lifecycle_status: LifecycleStatus;
  disclosure_state: DisclosureState;
  confirmation_status: ConfirmationStatus;
  last_confirmed_at: string | null;
  next_checkin_due_at: string | null;
  missed_checkins_count: number;
  is_simulation_session: boolean;
  started_at: string | null;
  paused_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  disclosure_applied?: string | null;
}

export interface SessionTransition {
  id: string;
  session_id: string;
  from_stage: string;
  to_stage: string;
  from_lifecycle_status: string;
  to_lifecycle_status: string;
  transition_type: string;
  trigger_source: string;
  reason: string | null;
  actor_user_id: string | null;
  created_at: string;
}

export interface GpsEvent {
  id: string;
  session_id: string;
  client_event_id: string;
  latitude: number | null;
  longitude: number | null;
  accuracy_m: number | null;
  speed_mps: number;
  heading_deg: number;
  gps_available: boolean;
  connectivity_status: string;
  is_simulated: boolean;
  source: string;
  route_deviation_m: number;
  stop_duration_s: number;
  signal_loss_duration_s: number;
  recorded_at: string;
  ingested_at: string;
  disclosure_applied?: string | null;
}

export interface TriggeredRule {
  rule_id: string;
  name: string;
  weight: number;
  observed_value: number;
  description: string;
}

export interface FeatureContribution {
  feature: string;
  importance: number;
  value: number;
}

export interface RiskAssessment {
  id: string;
  session_id: string;
  gps_event_id: string | null;
  risk_score: number;
  risk_category: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
  rule_score: number;
  ml_risk_score: number | null;
  ml_prediction: string;
  model_confidence: number;
  gps_reliability: number;
  model_version: string;
  triggered_rules: TriggeredRule[];
  feature_vector: Record<string, number>;
  feature_contributions: FeatureContribution[];
  explainable_assessment: string;
  recommended_action: string;
  created_at: string;
}

export interface GpsIngestResult {
  gps_event: GpsEvent;
  risk_assessment: RiskAssessment | null;
  idempotent_duplicate: boolean;
  session_lifecycle_status: LifecycleStatus;
  session_journey_stage: JourneyStage;
}

export interface EmergencyContact {
  id: string;
  owner_id: string;
  contact_user_id: string | null;
  contact_name: string;
  contact_email: string;
  contact_phone: string | null;
  relationship_label: string;
  invitation_status: "PENDING" | "ACCEPTED" | "REVOKED";
  can_view_live_location: boolean;
  can_receive_sos: boolean;
  priority_order: number;
  invited_at: string;
  responded_at: string | null;
  revoked_at: string | null;
}

export interface TrustedRelationship {
  contact_id: string;
  owner_id: string;
  owner_name: string;
  owner_email: string;
  relationship_label: string;
  invitation_status: "PENDING" | "ACCEPTED" | "REVOKED";
  can_view_live_location: boolean;
  can_receive_sos: boolean;
  invited_at: string;
}

export interface IncidentEvent {
  id: string;
  session_id: string | null;
  passenger_id: string;
  client_event_id: string | null;
  trigger_type: "MANUAL_SOS" | "DISCREET_DISTRESS" | "MISSED_CHECKIN_ESCALATION";
  is_discreet: boolean;
  ml_independent: boolean;
  status: "ACTIVE" | "ACKNOWLEDGED" | "RESOLVED" | "FALSE_ALARM";
  triggered_lat: number | null;
  triggered_lng: number | null;
  is_simulated_location: boolean;
  notes: string | null;
  triggered_at: string;
  acknowledged_by_id: string | null;
  acknowledged_at: string | null;
  resolved_by_id: string | null;
  resolved_at: string | null;
  resolution_notes: string | null;
  disclosure_applied?: string | null;
}

export interface NotificationEvent {
  id: string;
  client_event_id: string | null;
  incident_id: string | null;
  session_id: string | null;
  recipient_user_id: string | null;
  recipient_label: string;
  channel: string;
  is_simulated: boolean;
  delivery_status: "QUEUED" | "SENT" | "DELIVERED" | "FAILED";
  retry_count: number;
  title: string;
  message: string;
  payload: Record<string, unknown>;
  original_timestamp: string;
  sent_at: string | null;
  delivered_at: string | null;
  failed_reason: string | null;
  created_at: string;
}

export interface PrivacyPreference {
  user_id: string;
  share_with_trusted_contacts: boolean;
  normal_disclosure_level: "NONE" | "STATUS_ONLY" | "APPROXIMATE" | "EXACT";
  warning_disclosure_level: "STATUS_ONLY" | "APPROXIMATE" | "EXACT";
  emergency_disclosure_level: "APPROXIMATE" | "EXACT";
  completed_disclosure_level: "NONE" | "STATUS_ONLY";
  allow_temporary_links: boolean;
  allow_ml_risk_assessment: boolean;
  location_retention_hours: number;
  auto_purge_location_on_complete: boolean;
  updated_at: string;
}

export interface TemporaryAccessToken {
  id: string;
  session_id: string;
  label: string;
  max_disclosure_level: string;
  expires_at: string;
  revoked_at: string | null;
  view_count: number;
  last_accessed_at: string | null;
  created_at: string;
}

export interface TemporaryAccessTokenCreated {
  id: string;
  session_id: string;
  label: string;
  max_disclosure_level: string;
  expires_at: string;
  share_token: string;
  share_path: string;
  created_at: string;
}

export interface AccessLog {
  id: string;
  session_id: string;
  passenger_id: string;
  viewer_user_id: string | null;
  temp_token_id: string | null;
  access_channel: string;
  disclosure_state: string;
  disclosure_applied: string;
  decision_reason: string;
  created_at: string;
}

export interface NearbyAssistanceItem {
  id: string;
  name: string;
  category: string;
  latitude: number;
  longitude: number;
  distance_m: number;
  address: string;
  data_source: string;
  is_sample_data: boolean;
  verification_disclaimer: string;
}

export interface NearbyAssistanceResponse {
  latitude: number;
  longitude: number;
  radius_m: number;
  data_source: string;
  disclaimer: string;
  items: NearbyAssistanceItem[];
}

export interface MlModelInfo {
  available: boolean;
  model_version: string;
  algorithm: string;
  dataset_type: string;
  evaluation_disclaimer: string;
  metrics: {
    accuracy?: number;
    precision_macro?: number;
    recall_macro?: number;
    f1_macro?: number;
    high_risk_false_positive_rate?: number;
    high_risk_false_negative_rate?: number;
    confusion_matrix?: number[][];
  };
  feature_importances: Record<string, number>;
  feature_names: string[];
}

export interface QueuedOfflineEvent {
  client_event_id: string;
  session_id: string | null;
  event_type: "GPS_EVENT" | "STAGE_CONFIRMATION" | "CHECKIN" | "SOS";
  original_timestamp: string;
  payload: Record<string, unknown>;
  status: "queued" | "sent" | "delivered" | "failed";
  attempts: number;
  last_error?: string;
}
