import axios from "axios";

export function getApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    // 1. Check if explicitly set in localStorage override
    const override = localStorage.getItem("api_base_url");

    if (override && override.trim()) return override.trim();
  }

  const envUrl = (
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    ""
  ).trim();

  if (envUrl && !envUrl.includes("localhost:8000")) {
    return envUrl;
  }

  // If in browser and domain is NOT localhost, infer API domain or use envUrl
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host !== "localhost" && host !== "127.0.0.1") {
      // If deployed on custom domain (e.g. admin.lashara.lotsofnetwork.com)
      if (host.startsWith("admin.")) {
        return `${window.location.protocol}//${host.replace(/^admin\./, "api.")}/api/v1`;
      }
      if (envUrl) return envUrl;
    }
  }

  return envUrl || "http://localhost:8000/api/v1";
}

export const api = axios.create({
  baseURL: getApiBaseUrl(),
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  config.baseURL = getApiBaseUrl();
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("admin_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (!error.response && error.message === "Network Error") {
      console.warn(
        `[API_NETWORK_NOTICE]: FastAPI backend server is unreachable at ${getApiBaseUrl()}. Check backend service status.`
      );
    }
    return Promise.reject(error);
  }
);


export interface AppConfig {
  id: number;
  admob_enabled: boolean;
  ad_banner_unit_id: string;
  ad_interstitial_unit_id: string;
  ad_rewarded_unit_id: string;
  max_daily_free_messages: number;
  guest_ai_replies_limit?: number;
  rewarded_ad_bonus_messages?: number;
  rewarded_ads_enabled?: boolean;
  vip_limits_enabled?: boolean;
  vip_daily_ai_limit?: number;
  maintenance_mode: boolean;

  // AI Emergency Controls
  ai_generation_enabled?: boolean;
  global_daily_ai_limit?: number;

  // App Release Version Control (Soft & Hard Updates)
  min_supported_version?: string;
  latest_version?: string;
  force_update_message?: string;
  play_store_url?: string;

  // Provider Vault & Model Router Settings
  gemini_api_key?: string;
  openai_api_key?: string;
  deepseek_api_key?: string;
  openrouter_api_key?: string;

  // Cloud CDN Settings
  cloudinary_cloud_name?: string;
  cloudinary_api_key?: string;
  cloudinary_api_secret?: string;

  // Google OAuth Settings
  google_client_id?: string;

  // Email SMTP Settings
  smtp_host?: string;
  smtp_port?: number;
  smtp_user?: string;
  smtp_password?: string;
  smtp_from_email?: string;

  free_user_provider: string;
  free_user_model: string;
  vip_user_provider: string;
  vip_user_model: string;

  updated_at: string;
}

export interface EnvStatusItem {
  key: string;
  name: string;
  category: string;
  is_configured: boolean;
  description: string;
  details?: string;
}

export interface AuditLog {
  id: string;
  admin_id: string;
  admin_email: string;
  action: string;
  target_type?: string;
  target_id?: string;
  details?: string;
  created_at: string;
}

export interface BannedIP {
  id: string;
  ip_address: string;
  reason?: string;
  created_at: string;
}

export interface Report {
  id: string;
  user_id?: string;
  character_id?: string;
  conversation_id?: string;
  message_id?: string;
  reason: string;
  details?: string;
  status: "pending" | "reviewed" | "resolved" | "dismissed";
  created_at: string;
}

export interface ModelUsageBreakdown {
  model_name: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
}

export interface SystemErrorLog {
  id: string;
  error_type: string;
  severity: "critical" | "warning" | "info" | string;
  source: string;
  message: string;
  user_email?: string;
  created_at: string;
}

export interface GuestFunnelMetrics {
  guests_today: number;
  guests_7d: number;
  guests_30d: number;
  total_guests: number;
  total_conversions: number;
  conversion_rate_pct: number;
  total_guest_ai_replies: number;
  funnel_sessions_created: number;
  funnel_chat_started: number;
  funnel_gate_shown: number;
  funnel_converted: number;
}

export interface AnalyticsData {
  total_users: number;
  active_users: number;
  verified_users: number;
  total_conversations: number;
  total_messages: number;
  total_tokens_used: number;
  estimated_ai_cost_usd: number;
  pending_reports_count: number;
  model_breakdown: ModelUsageBreakdown[];
  total_error_logs?: number;
  ai_quota_errors?: number;
  smtp_errors?: number;
  recent_errors?: SystemErrorLog[];
}

export interface Character {
  id: string;
  name: string;
  title: string;
  tagline?: string;
  description?: string;
  system_prompt: string;
  greeting?: string;
  avatar_url?: string;
  banner_url?: string;
  personality_tags?: string[];
  relationship_status?: string;
  category: string;
  is_public: boolean;
  access_level?: string;
  is_featured?: boolean;
  is_active?: boolean;
  approval_status?: "approved" | "pending" | "rejected" | string;
  rejection_reason?: string | null;
  is_deleted?: boolean;
  total_time_spent_seconds?: number;
  access_code?: string;
  locked?: boolean;
  creator_id?: string;
  creator_email?: string;
  created_at: string;
}

export interface PopularCharacter {
  id: string;
  name: string;
  title: string;
  avatar_url?: string | null;
  category: string;
  is_public: boolean;
  approval_status: string;
  is_deleted: boolean;
  creator_email?: string | null;
  total_conversations: number;
  total_messages: number;
  total_favorites: number;
  total_time_spent_seconds: number;
  created_at: string;
}


export interface AdminUser {
  id: string;
  email: string;
  full_name?: string;
  is_active: boolean;
  is_superuser: boolean;
  is_verified: boolean;
  is_premium: boolean;
  // Task 11 Fix 3: raw google_id PII replaced with safe boolean on the backend.
  has_google_account: boolean;
  has_fcm_token?: boolean;
  push_notifications_enabled?: boolean;
  total_tokens_used: number;
  total_conversations: number;
  created_at: string;
}

export interface TrendPoint {
  date_label: string;
  total_users: number;
  premium_users: number;
  free_users: number;
  guest_sessions: number;
  conversions: number;
  tokens_used: number;
  ai_cost_usd: number;
}

export interface AnalyticsTrendsResponse {
  range: "1w" | "1m" | "1y" | "5y";
  points: TrendPoint[];
}

export interface CharacterDistributionPoint {
  character_id: string;
  character_name: string;
  message_count: number;
  percentage: number;
}

export interface DeletedUserRecord {
  id: string;
  email: string;
  original_user_id?: string | null;
  deletion_requested_at?: string | null;
  permanently_deleted_at: string;
}

export interface NotificationCampaign {
  id: string;
  title: string;
  body: string;
  target_screen: string;
  sent_count: number;
  click_count: number;
  created_at: string;
  ctr_percent: number;
}

export interface NotificationAnalyticsResponse {
  total_campaigns: number;
  total_sent: number;
  total_clicks: number;
  average_ctr_percent: number;
  firebase_configured: boolean;
  campaigns: NotificationCampaign[];
}

export const notificationApi = {
  sendTest: (payload: { email: string; title: string; body: string; target_screen?: string }) =>
    api.post<{ status: string; detail: string }>("/admin/notifications/send-test", payload),

  broadcast: (payload: { title: string; body: string; target_screen: string }) =>
    api.post<NotificationCampaign>("/admin/notifications/broadcast", payload),

  getAnalytics: () =>
    api.get<NotificationAnalyticsResponse>("/admin/notifications/analytics"),
};
