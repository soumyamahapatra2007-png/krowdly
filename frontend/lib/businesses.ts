
import { ApiError, apiFetch } from "./api";

export interface BackendBusiness {
  id: number;
  owner_id: number;
  name: string;
  category: string;
  description: string | null;
  address: string;
  capacity: number;
  latitude: number | null;
  longitude: number | null;
  phone: string | null;
  is_active: boolean;
  created_at: string;
}

export interface NearbyBusiness {
  id: number;
  name: string;
  category: string;
  address: string;
  latitude: number;
  longitude: number;
  distance_km: number;
}

export interface NearbyBusinessesResponse {
  radius_km: number;
  total: number;
  businesses: NearbyBusiness[];
}

export interface BusinessCreateInput {
  name: string;
  category: string;
  description: string | null;
  address: string;
  capacity: number;
  latitude: number;
  longitude: number;
  phone: string | null;
}

export interface BusinessUpdateInput {
  name?: string;
  category?: string;
  description?: string | null;
  address?: string;
  capacity?: number;
  latitude?: number;
  longitude?: number;
  phone?: string | null;
}

export interface BusinessService {
  id: number;
  business_id: number;
  name: string;
  description: string | null;
  price: number;
  duration_minutes: number | null;
}

export interface BusinessHours {
  id?: number;
  business_id?: number;
  day_of_week: number;
  is_closed: boolean;
  opens_at: string | null;
  closes_at: string | null;
}

export interface OccupancyRecord {
  id: number;
  business_id: number;
  camera_id: number | null;
  people_count: number;
  capacity: number;
  crowd_level: string;
  estimated_wait_minutes: number;
  confidence_score: number;
  camera_health: string;
  source: string;
  recorded_at: string;
}

export interface OccupancyCreateInput {
  camera_id?: number;
  people_count: number;
  capacity: number;
  crowd_level: string;
  estimated_wait_minutes: number;
  observed_at?: string;
  confidence_score?: number;
  camera_health?: string;
  source?: string;
}

export interface Recommendation {
  start_hour: number;
  end_hour: number;
  average_occupancy_percent: number;
}

export interface RecommendationResponse {
  available: boolean;
  message: string;
  times: Recommendation[];
}

export interface OperationsProfile {
  id: number;
  business_id: number;
  profile_type: "salon" | "restaurant" | "other";
  employees_count: number | null;
  available_employees: number | null;
  service_stations: number | null;
  haircut_duration_minutes: number | null;
  beard_duration_minutes: number | null;
  other_service_duration_minutes: number | null;
  seating_capacity: number | null;
  table_count: number | null;
  dining_duration_minutes: number | null;
  average_table_turnover_per_hour: number | null;
  service_capacity: number | null;
  available_service_capacity: number | null;
  default_service_duration_minutes: number | null;
  created_at: string;
  updated_at: string | null;
}

export type OperationsProfileInput = Omit<
  OperationsProfile,
  "id" | "business_id" | "profile_type" | "created_at" | "updated_at"
>;

export interface PredictionWindow {
  start_hour: number;
  end_hour: number;
  average_occupancy_percent: number;
  crowd_level: string;
  is_open: boolean;
  sample_count: number;
  data_source: string;
}

export interface SmartPredictionResponse {
  available: boolean;
  message: string;
  category_type: "salon" | "restaurant" | "other";
  is_open_now: boolean;
  current_occupancy_percent: number | null;
  estimated_wait_minutes: number | null;
  wait_method: string;
  data_quality: "low" | "medium" | "high";
  confidence_percent: number;
  next_hours: PredictionWindow[];
  busy_periods: PredictionWindow[];
  quiet_periods: PredictionWindow[];
  recommended_times: PredictionWindow[];
  historical_peak_hours: PredictionWindow[];
  historical_quiet_hours: PredictionWindow[];
}

export interface SecurityAlertSettings {
  id: number;
  business_id: number;
  enabled: boolean;
  after_hours_enabled: boolean;
  occupancy_threshold_percent: number;
  grace_period_minutes: number;
  required_confirmed_frames: number;
  empty_frames_to_clear: number;
  sms_enabled: boolean;
}

export interface SecurityAlert {
  id: number;
  business_id: number;
  alert_type: string;
  message: string;
  status: string;
  created_at: string;
  camera_id: number | null;
  event_key: string | null;
  detected_at: string | null;
  notification_status: "sent" | "demo" | "unavailable" | "failed" | "disabled" | string;
  notification_provider_message_id: string | null;
  notification_error: string | null;
}

export interface SecurityScheduleException {
  id: number;
  business_id: number;
  exception_date: string;
  label: string;
  is_closed: boolean;
  opens_at: string | null;
  closes_at: string | null;
  enabled: boolean;
}

export interface SecurityTrustedWindow {
  id: number;
  business_id: number;
  day_of_week: number | null;
  exception_date: string | null;
  label: string;
  starts_at: string;
  ends_at: string;
  enabled: boolean;
}

export interface PhoneVerificationRequestResponse {
  status: string;
  message: string;
  demo_code: string | null;
}

export interface CameraRecord {
  id: number;
  business_id: number;
  name: string;
  source_type: string;
  is_active: boolean;
  status: string;
  created_at: string;
  last_seen_at: string | null;
  owner_consent_granted: boolean;
  consent_granted_at: string | null;
}

export interface CameraCreateInput {
  name: string;
  source_type: string;
  owner_consent_granted: boolean;
}

export interface CameraUpdateInput {
  name?: string;
  is_active?: boolean;
}

export async function getBusinesses(): Promise<BackendBusiness[]> {
  return apiFetch<BackendBusiness[]>("/api/v1/businesses/");
}

export async function getMyBusinesses(): Promise<BackendBusiness[]> {
  return apiFetch<BackendBusiness[]>("/api/v1/businesses/mine");
}

export async function getBusiness(
  id: number
): Promise<BackendBusiness> {
  return apiFetch<BackendBusiness>(`/api/v1/businesses/${id}`);
}

export async function createBusiness(
  business: BusinessCreateInput
): Promise<BackendBusiness> {
  return apiFetch<BackendBusiness>("/api/v1/businesses/", {
    method: "POST",
    body: JSON.stringify(business),
  });
}

export async function updateBusiness(
  businessId: number,
  business: BusinessUpdateInput
): Promise<BackendBusiness> {
  return apiFetch<BackendBusiness>("/api/v1/businesses/" + businessId, {
    method: "PATCH",
    body: JSON.stringify(business),
  });
}

export async function deleteBusiness(businessId: number): Promise<void> {
  await apiFetch<void>("/api/v1/businesses/" + businessId, {
    method: "DELETE",
  });
}

export async function getNearbyBusinesses(
  latitude: number,
  longitude: number,
  radiusKm: number
): Promise<NearbyBusinessesResponse> {
  const params = new URLSearchParams({
    latitude: String(latitude),
    longitude: String(longitude),
    radius_km: String(radiusKm),
  });

  return apiFetch<NearbyBusinessesResponse>(
    `/api/v1/locations/nearby?${params.toString()}`
  );
}

export async function getLatestOccupancy(
  businessId: number
): Promise<OccupancyRecord | null> {
  try {
    return await apiFetch<OccupancyRecord>(
      `/api/v1/occupancy/${businessId}/latest`
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return null;
    }

    throw error;
  }
}

export async function getOccupancyHistory(
  businessId: number
): Promise<OccupancyRecord[]> {
  return apiFetch<OccupancyRecord[]>(
    `/api/v1/occupancy/${businessId}/history`
  );
}

export async function getBusinessServices(
  businessId: number
): Promise<BusinessService[]> {
  return apiFetch<BusinessService[]>(
    "/api/v1/businesses/" + businessId + "/services"
  );
}

export async function createBusinessService(
  businessId: number,
  service: Omit<BusinessService, "id" | "business_id">
): Promise<BusinessService> {
  return apiFetch<BusinessService>(
    "/api/v1/businesses/" + businessId + "/services",
    {
      method: "POST",
      body: JSON.stringify(service),
    }
  );
}

export async function updateBusinessService(
  businessId: number,
  serviceId: number,
  service: Partial<Omit<BusinessService, "id" | "business_id">>
): Promise<BusinessService> {
  return apiFetch<BusinessService>(
    "/api/v1/businesses/" +
      businessId +
      "/services/" +
      serviceId,
    {
      method: "PATCH",
      body: JSON.stringify(service),
    }
  );
}

export async function deleteBusinessService(
  businessId: number,
  serviceId: number
): Promise<void> {
  await apiFetch<void>(
    "/api/v1/businesses/" +
      businessId +
      "/services/" +
      serviceId,
    {
      method: "DELETE",
    }
  );
}

export async function getBusinessHours(
  businessId: number
): Promise<BusinessHours[]> {
  return apiFetch<BusinessHours[]>(
    "/api/v1/businesses/" + businessId + "/hours"
  );
}

export async function updateBusinessHours(
  businessId: number,
  hours: Omit<BusinessHours, "id" | "business_id">[]
): Promise<BusinessHours[]> {
  return apiFetch<BusinessHours[]>(
    "/api/v1/businesses/" + businessId + "/hours",
    {
      method: "PUT",
      body: JSON.stringify(hours),
    }
  );
}

export async function getRecommendations(
  businessId: number
): Promise<RecommendationResponse> {
  return apiFetch<RecommendationResponse>(
    "/api/v1/businesses/" + businessId + "/recommendations"
  );
}

export async function getOperationsProfile(
  businessId: number
): Promise<OperationsProfile | null> {
  return apiFetch<OperationsProfile | null>(
    "/api/v1/businesses/" + businessId + "/operations-profile"
  );
}

export async function saveOperationsProfile(
  businessId: number,
  profile: OperationsProfileInput
): Promise<OperationsProfile> {
  return apiFetch<OperationsProfile>(
    "/api/v1/businesses/" + businessId + "/operations-profile",
    {
      method: "PUT",
      body: JSON.stringify(profile),
    }
  );
}

export async function getSmartPredictions(
  businessId: number
): Promise<SmartPredictionResponse> {
  return apiFetch<SmartPredictionResponse>(
    "/api/v1/businesses/" + businessId + "/smart-predictions"
  );
}

export async function getAlertSettings(
  businessId: number
): Promise<SecurityAlertSettings> {
  return apiFetch<SecurityAlertSettings>(
    "/api/v1/security/" + businessId + "/alert-settings"
  );
}

export async function updateAlertSettings(
  businessId: number,
  settings: Omit<
    SecurityAlertSettings,
    "id" | "business_id"
  >
): Promise<SecurityAlertSettings> {
  return apiFetch<SecurityAlertSettings>(
    "/api/v1/security/" + businessId + "/alert-settings",
    {
      method: "PUT",
      body: JSON.stringify(settings),
    }
  );
}

export async function getSecurityAlerts(
  businessId: number
): Promise<SecurityAlert[]> {
  return apiFetch<SecurityAlert[]>(
    "/api/v1/security/" + businessId + "/alerts"
  );
}

export async function getScheduleExceptions(
  businessId: number
): Promise<SecurityScheduleException[]> {
  return apiFetch<SecurityScheduleException[]>(
    "/api/v1/security/" + businessId + "/schedule-exceptions"
  );
}

export async function createScheduleException(
  businessId: number,
  exception: Omit<SecurityScheduleException, "id" | "business_id">
): Promise<SecurityScheduleException> {
  return apiFetch<SecurityScheduleException>(
    "/api/v1/security/" + businessId + "/schedule-exceptions",
    { method: "POST", body: JSON.stringify(exception) }
  );
}

export async function deleteScheduleException(
  businessId: number,
  exceptionId: number
): Promise<void> {
  await apiFetch<void>(
    "/api/v1/security/" + businessId + "/schedule-exceptions/" + exceptionId,
    { method: "DELETE" }
  );
}

export async function getTrustedWindows(
  businessId: number
): Promise<SecurityTrustedWindow[]> {
  return apiFetch<SecurityTrustedWindow[]>(
    "/api/v1/security/" + businessId + "/trusted-windows"
  );
}

export async function createTrustedWindow(
  businessId: number,
  window: Omit<SecurityTrustedWindow, "id" | "business_id">
): Promise<SecurityTrustedWindow> {
  return apiFetch<SecurityTrustedWindow>(
    "/api/v1/security/" + businessId + "/trusted-windows",
    { method: "POST", body: JSON.stringify(window) }
  );
}

export async function deleteTrustedWindow(
  businessId: number,
  windowId: number
): Promise<void> {
  await apiFetch<void>(
    "/api/v1/security/" + businessId + "/trusted-windows/" + windowId,
    { method: "DELETE" }
  );
}

export async function requestPhoneVerification(
  phone: string
): Promise<PhoneVerificationRequestResponse> {
  return apiFetch<PhoneVerificationRequestResponse>(
    "/api/v1/auth/me/phone/request-verification",
    { method: "POST", body: JSON.stringify({ phone }) }
  );
}

export async function verifyOwnerPhone(otp: string): Promise<void> {
  await apiFetch<void>("/api/v1/auth/me/phone/verify", {
    method: "POST",
    body: JSON.stringify({ otp }),
  });
}

export async function getBusinessCameras(
  businessId: number
): Promise<CameraRecord[]> {
  return apiFetch<CameraRecord[]>(
    "/api/v1/security/" + businessId + "/cameras"
  );
}

export async function createBusinessCamera(
  businessId: number,
  camera: CameraCreateInput
): Promise<CameraRecord> {
  return apiFetch<CameraRecord>(
    "/api/v1/security/" + businessId + "/cameras",
    {
      method: "POST",
      body: JSON.stringify(camera),
    }
  );
}

export async function updateBusinessCamera(
  businessId: number,
  cameraId: number,
  camera: CameraUpdateInput
): Promise<CameraRecord> {
  return apiFetch<CameraRecord>(
    "/api/v1/security/" + businessId + "/cameras/" + cameraId,
    {
      method: "PATCH",
      body: JSON.stringify(camera),
    }
  );
}

export async function updateBusinessCameraPermission(
  businessId: number,
  cameraId: number,
  ownerConsentGranted: boolean
): Promise<CameraRecord> {
  return apiFetch<CameraRecord>(
    "/api/v1/security/" +
      businessId +
      "/cameras/" +
      cameraId +
      "/permission",
    {
      method: "POST",
      body: JSON.stringify({
        owner_consent_granted: ownerConsentGranted,
      }),
    }
  );
}

export async function deleteBusinessCamera(
  businessId: number,
  cameraId: number
): Promise<void> {
  await apiFetch<void>(
    "/api/v1/security/" + businessId + "/cameras/" + cameraId,
    {
      method: "DELETE",
    }
  );
}

export async function submitOccupancy(
  businessId: number,
  occupancy: OccupancyCreateInput
): Promise<OccupancyRecord> {
  return apiFetch<OccupancyRecord>(`/api/v1/occupancy/${businessId}`, {
    method: "POST",
    body: JSON.stringify(occupancy),
  });
}
