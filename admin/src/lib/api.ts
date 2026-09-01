import axios from "axios";

export function getApiBaseUrl(): string {
  // 1. Check if explicitly set in localStorage override
  if (typeof window !== "undefined") {
    const override = localStorage.getItem("api_base_url");
    if (override && override.trim()) return override.trim();
  }

  // 2. Authoritative Environment Variable (Railway / Production config)
  const envUrl = (
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    ""
  ).trim();
  if (envUrl) {
    return envUrl;
  }

  // 3. Fallback for Local Development & LAN Testing
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (/^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(host)) {
      return `${window.location.protocol}//${host}:8000/api/v1`;
    }
  }

  return "http://localhost:8000/api/v1";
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
    } else if (error.response?.status === 401) {
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
        localStorage.removeItem("admin_token");
        window.location.href = "/login?expired=1";
      }
    }
    return Promise.reject(error);
  }
);

/** Human-readable error message parser for all admin API endpoints */
export function formatApiError(err: any, fallback = "An unexpected error occurred."): string {
  if (!err) return fallback;
  if (typeof err === "string") return err;
  if (err.response?.data?.detail) {
    const detail = err.response.data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((d: any) => d.msg || JSON.stringify(d)).join(", ");
    }
    return JSON.stringify(detail);
  }
  if (err.message === "Network Error") {
    return "Unable to connect to the backend server. Please check your network or server status.";
  }
  if (err.message) return err.message;
  return fallback;
}


export interface AppConfig {
  id: number;
  admob_enabled: boolean;
  ad_banner_unit_id: string;
  ad_interstitial_unit_id: string;
  ad_rewarded_unit_id: string;
  max_daily_free_messages: number;
  guest_experience_enabled?: boolean;
  guest_ai_replies_limit?: number;
  guest_avatar_url?: string | null;
  interstitial_ad_frequency?: number;
  rewarded_ad_bonus_messages?: number;
  rewarded_ads_enabled?: boolean;
  vip_limits_enabled?: boolean;
  vip_daily_ai_limit?: number;
  maintenance_mode: boolean;
  daily_streak_banner_enabled?: boolean;

  // AI Emergency Controls
  ai_generation_enabled?: boolean;
  ai_system_prompt_preamble?: string | null;
  global_daily_ai_limit?: number;

  // App Release Version Control (Soft & Hard Updates)
  min_supported_version?: string;
  latest_version?: string;
  force_update_message?: string;
  play_store_url?: string;

  // Home Recommendation & Banner Controls
  home_recommendations_enabled?: boolean;
  home_exploration_pct?: number;
  home_recently_shown_cooldown_hours?: number;
  promotional_banners_enabled?: boolean;
  banner_placement_frequency?: number;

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
  free_ai_key_id?: number | null;
  vip_user_provider: string;
  vip_user_model: string;
  vip_ai_key_id?: number | null;

  updated_at: string;
}

export interface AIKeyConfig {
  id: number;
  name: string;
  provider: string;
  model_name: string;
  api_key_masked: string;
  is_active: boolean;
  input_price_per_1m?: number | null;
  output_price_per_1m?: number | null;
  is_free_tier: boolean;
  is_vip_tier: boolean;
  created_at: string;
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

export interface DashboardKPIItem {
  key: string;
  label: string;
  current_value: number;
  previous_value: number;
  change_pct: number;
  trend_direction: "up" | "down" | "flat";
  formatted_value: string;
  formatted_change: string;
  unit?: string | null;
}

export interface DashboardKPISummary {
  total_users: DashboardKPIItem;
  active_users: DashboardKPIItem;
  new_users: DashboardKPIItem;
  vip_users: DashboardKPIItem;
  revenue: DashboardKPIItem;
  ai_cost: DashboardKPIItem;
  ai_generations: DashboardKPIItem;
  guest_conversion: DashboardKPIItem;
  pending_reports: DashboardKPIItem;
  system_errors: DashboardKPIItem;
}

export interface DashboardChartPoint {
  date_label: string;
  timestamp: string;
  new_users: number;
  total_users: number;
  active_vip_count: number;
  new_vips: number;
  gross_revenue_usd: number;
  refund_usd: number;
  net_revenue_usd: number;
  ai_cost_usd: number;
  ai_generations: number;
  guest_sessions: number;
  guest_signups: number;
  guest_conversion_rate_pct: number;
}

export interface DashboardCharts {
  user_growth: DashboardChartPoint[];
  vip_growth: DashboardChartPoint[];
  revenue: DashboardChartPoint[];
  ai_cost: DashboardChartPoint[];
  ai_generations: DashboardChartPoint[];
  guest_conversion: DashboardChartPoint[];
  timeline: DashboardChartPoint[];
}

export interface AdminDashboardResponse {
  period: "7d" | "30d" | "12m" | "5y" | string;
  generated_at: string;
  kpis: DashboardKPISummary;
  charts: DashboardCharts;
}

export interface AIProviderBreakdownItem {
  provider: string;
  generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
  percentage: number;
}

export interface AIModelBreakdownItem {
  model_name: string;
  provider?: string;
  generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
  percentage: number;
}

export interface AITierBreakdownItem {
  tier: string;
  generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
  avg_cost_per_generation_usd: number;
}

export interface AITopUserItem {
  user_id: string;
  email?: string;
  full_name?: string;
  is_premium: boolean;
  generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
  avg_cost_per_generation_usd: number;
}

export interface AITrendPoint {
  date_label: string;
  timestamp: string;
  generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  cost_usd: number;
  failed_generations: number;
}

export interface AdminAIAnalyticsResponse {
  range: string;
  total_generations: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  avg_cost_per_generation_usd: number;
  failed_generations_count: number;
  provider_breakdown: AIProviderBreakdownItem[];
  model_breakdown: AIModelBreakdownItem[];
  tier_breakdown: AITierBreakdownItem[];
  top_users: AITopUserItem[];
  trends: AITrendPoint[];
}

export interface GuestFunnelStageItem {
  stage_key: string;
  stage_name: string;
  count: number;
  conversion_from_previous_pct: number;
  conversion_from_start_pct: number;
  drop_off_count: number;
}

export interface GuestFunnelTrendPoint {
  date_label: string;
  timestamp: string;
  sessions_created: number;
  chats_started: number;
  gates_shown: number;
  signups: number;
  returning_logins: number;
  vip_conversions: number;
  conversion_rate_pct: number;
}

export interface AdminGuestFunnelResponse {
  range: string;
  total_guest_sessions: number;
  total_chats_started: number;
  total_gates_shown: number;
  total_signups: number;
  total_returning_logins: number;
  total_active_users: number;
  total_vip_conversions: number;
  overall_conversion_rate_pct: number;
  stages: GuestFunnelStageItem[];
  trends: GuestFunnelTrendPoint[];
}

export interface CharacterAnalyticsItem {
  character_id: string;
  name: string;
  avatar_url?: string | null;
  category: string;
  is_featured: boolean;
  is_active: boolean;
  conversations_count: number;
  messages_count: number;
  registered_messages: number;
  guest_messages: number;
  unique_users: number;
  favorites_count: number;
  popularity_rank: number;
  popularity_score: number;
}

export interface AdminCharacterAnalyticsResponse {
  total_characters: number;
  total_messages: number;
  total_conversations: number;
  total_favorites: number;
  characters: CharacterAnalyticsItem[];
}

export const analyticsApi = {
  getSystemAnalytics: () =>
    api.get<AnalyticsData & { dau: number; wau: number; mau: number }>("/admin/analytics"),
  getTrends: (range: string = "7d") =>
    api.get<AnalyticsTrendsResponse>(`/admin/analytics/trends?range=${range}`),
  getPaymentTrends: (range: string = "7d", environment: string = "ALL") =>
    api.get<{ range: string; points: Array<any> }>(`/admin/payments/trends?range=${range}&environment=${environment}`),
  getSubscriptionTrends: (range: string = "7d", environment: string = "ALL") =>
    api.get<{ range: string; points: Array<any> }>(`/admin/subscriptions/trends?range=${range}&environment=${environment}`),
};

export const dashboardApi = {
  getDashboard: (period: string = "7d") =>
    api.get<AdminDashboardResponse>(`/admin/dashboard?period=${period}`),
  getAIAnalytics: (range: string = "7d") =>
    api.get<AdminAIAnalyticsResponse>(`/admin/analytics/ai?range=${range}`),
  getGuestFunnel: (range: string = "7d") =>
    api.get<AdminGuestFunnelResponse>(`/admin/analytics/guest-funnel?range=${range}`),
  getCharacterAnalytics: (params: Record<string, any> = {}) =>
    api.get<AdminCharacterAnalyticsResponse>("/admin/analytics/characters", { params }),
  getCharacterDistribution: () =>
    api.get<CharacterDistributionPoint[]>("/admin/analytics/character-distribution"),
};

export interface AdminPaymentTransaction {
  id: string;
  user_id: string;
  user_email?: string | null;
  transaction_id: string;
  original_transaction_id?: string | null;
  product_id: string;
  store: string;
  environment: string;
  amount_usd?: number | null;
  currency: string;
  status: string;
  event_type: string;
  purchased_at?: string | null;
  expires_at?: string | null;
  created_at: string;
}

export interface AdminPaymentListResponse {
  total: number;
  page: number;
  limit: number;
  gross_revenue_usd: number;
  refund_volume_usd: number;
  net_revenue_usd: number;
  items: AdminPaymentTransaction[];
}

export interface AdminPaymentSummaryResponse {
  gross_revenue_usd: number;
  refunds_usd: number;
  net_revenue_usd: number;
  total_transactions: number;
  successful_transactions: number;
  refund_count: number;
  active_vip_count: number;
  monthly_subscriptions_count: number;
  yearly_subscriptions_count: number;
  records_with_amount_count: number;
  records_missing_amount_count: number;
}

export interface AdminSubscriptionItem {
  user_id: string;
  user_email?: string | null;
  user_full_name?: string | null;
  is_premium: boolean;
  status: "ACTIVE" | "CANCELLED" | "EXPIRED" | string;
  product_id?: string | null;
  plan_name?: string | null;
  store?: string | null;
  environment?: string | null;
  original_transaction_id?: string | null;
  latest_transaction_id?: string | null;
  purchased_at?: string | null;
  expires_at?: string | null;
  user_created_at?: string | null;
  last_active_date?: string | null;
}

export interface AdminSubscriptionListResponse {
  total: number;
  page: number;
  limit: number;
  items: AdminSubscriptionItem[];
}

export interface AdminSubscriptionSummaryResponse {
  active_vip_count: number;
  monthly_subscriptions_count: number;
  yearly_subscriptions_count: number;
  new_vip_today: number;
  new_vip_7d: number;
  new_vip_30d: number;
  vip_growth_rate_pct: number;
}

export interface AdminUserListResponse {
  total: number;
  page: number;
  limit: number;
  items: AdminUser[];
}

export const paymentApi = {
  list: (params: Record<string, any> = {}) =>
    api.get<AdminPaymentListResponse>("/admin/payments", { params }),
  getById: (id: string) =>
    api.get<AdminPaymentTransaction>(`/admin/payments/${id}`),
  getSummary: (environment: string = "ALL") =>
    api.get<AdminPaymentSummaryResponse>(`/admin/payments/summary?environment=${environment}`),
};

export const subscriptionApi = {
  list: (params: Record<string, any> = {}) =>
    api.get<AdminSubscriptionListResponse>("/admin/subscriptions", { params }),
  getById: (id: string) =>
    api.get<AdminSubscriptionItem>(`/admin/subscriptions/${id}`),
  getSummary: (environment: string = "ALL") =>
    api.get<AdminSubscriptionSummaryResponse>(`/admin/subscriptions/summary?environment=${environment}`),
};

export const userApi = {
  list: (params: Record<string, any> = {}) =>
    api.get<AdminUserListResponse>("/admin/users", { params }),
  getById: (id: string) =>
    api.get<AdminUser>(`/admin/users/${id}`),
  update: (id: string, payload: Partial<AdminUser>) =>
    api.put<AdminUser>(`/admin/users/${id}`, payload),
  delete: (id: string) =>
    api.delete(`/admin/users/${id}`),
  getPayments: (userId: string) =>
    api.get<AdminPaymentListResponse>(`/admin/payments?user_id=${userId}`),
};

export const characterApi = {
  list: (params: Record<string, any> = {}) =>
    api.get<Character[]>("/admin/characters", { params }),
  getById: (id: string) =>
    api.get<Character>(`/admin/characters/${id}`),
  create: (payload: Partial<Character>) =>
    api.post<Character>("/admin/characters", payload),
  update: (id: string, payload: Partial<Character>) =>
    api.put<Character>(`/admin/characters/${id}`, payload),
  delete: (id: string) =>
    api.delete(`/admin/characters/${id}`),
};

export const reportApi = {
  list: (params: Record<string, any> = {}) =>
    api.get<Report[]>("/admin/reports", { params }),
  update: (id: string, payload: { status: string; resolution_notes?: string }) =>
    api.put<Report>(`/admin/reports/${id}`, payload),
};

export const notificationApi = {
  sendTest: (payload: { email: string; title: string; body: string; target_screen?: string }) =>
    api.post<{ status: string; detail: string }>("/admin/notifications/send-test", payload),

  broadcast: (payload: { title: string; body: string; target_screen: string }) =>
    api.post<NotificationCampaign>("/admin/notifications/broadcast", payload),

  getAnalytics: () =>
    api.get<NotificationAnalyticsResponse>("/admin/notifications/analytics"),
};

export interface PromotionalBanner {
  id: string;
  title: string;
  media_url: string;
  media_type: "image" | "gif" | string;
  destination_url: string;
  is_active: boolean;
  start_time?: string | null;
  end_time?: string | null;
  created_at: string;
  updated_at: string;
  impressions_count?: number;
  clicks_count?: number;
  ctr?: number;
}

export interface BannerAnalyticsItem {
  banner_id: string;
  title: string;
  media_url: string;
  media_type: string;
  destination_url: string;
  is_active: boolean;
  impressions: number;
  clicks: number;
  ctr: number;
}

export interface BannerAnalyticsSummary {
  period: string;
  total_impressions: number;
  total_clicks: number;
  average_ctr: number;
  banners: BannerAnalyticsItem[];
}

export const bannerApi = {
  list: () =>
    api.get<PromotionalBanner[]>("/admin/banners"),
  getById: (id: string) =>
    api.get<PromotionalBanner>(`/admin/banners/${id}`),
  create: (payload: {
    title: string;
    media_url: string;
    media_type: string;
    destination_url: string;
    is_active?: boolean;
    start_time?: string | null;
    end_time?: string | null;
  }) =>
    api.post<PromotionalBanner>("/admin/banners", payload),
  update: (id: string, payload: Partial<{
    title: string;
    media_url: string;
    media_type: string;
    destination_url: string;
    is_active: boolean;
    start_time?: string | null;
    end_time?: string | null;
  }>) =>
    api.put<PromotionalBanner>(`/admin/banners/${id}`, payload),
  toggle: (id: string) =>
    api.patch<PromotionalBanner>(`/admin/banners/${id}/toggle`),
  delete: (id: string) =>
    api.delete(`/admin/banners/${id}`),
  getAnalytics: (period: string = "30d") =>
    api.get<BannerAnalyticsSummary>(`/admin/banners/analytics?period=${period}`),
  uploadMedia: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post<{ url: string }>("/uploads/banner", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};

export interface HomeFeedSettings {
  recommendations_enabled: boolean;
  exploration_pct: number;
  recently_shown_cooldown_hours: number;
  featured_characters_enabled: boolean;
  banners_enabled: boolean;
  banner_placement_frequency: number;
}

export const homeSettingsApi = {
  get: () =>
    api.get<HomeFeedSettings>("/admin/home/settings"),
  update: (payload: Partial<{
    recommendations_enabled: boolean;
    exploration_pct: number;
    recently_shown_cooldown_hours: number;
    featured_characters_enabled: boolean;
    banners_enabled: boolean;
    banner_placement_frequency: number;
  }>) =>
    api.patch<HomeFeedSettings>("/admin/home/settings", payload),
};

export const aiKeysApi = {
  list: () => api.get<AIKeyConfig[]>("/admin/ai-keys"),
  create: (payload: {
    name: string;
    provider: string;
    model_name: string;
    api_key: string;
    is_active?: boolean;
    input_price_per_1m?: number | null;
    output_price_per_1m?: number | null;
  }) => api.post<AIKeyConfig>("/admin/ai-keys", payload),
  update: (
    id: number,
    payload: Partial<{
      name: string;
      provider: string;
      model_name: string;
      api_key: string;
      is_active: boolean;
      input_price_per_1m?: number | null;
      output_price_per_1m?: number | null;
    }>
  ) => api.patch<AIKeyConfig>(`/admin/ai-keys/${id}`, payload),
  delete: (id: number) =>
    api.delete<{ detail: string }>(`/admin/ai-keys/${id}`),
};
