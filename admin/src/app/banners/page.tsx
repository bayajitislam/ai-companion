"use client";

import { useEffect, useState } from "react";
import {
  bannerApi,
  formatApiError,
  PromotionalBanner,
  BannerAnalyticsSummary,
  homeSettingsApi,
  HomeFeedSettings,
} from "@/lib/api";
import {
  Megaphone,
  Plus,
  Eye,
  MousePointerClick,
  Percent,
  RefreshCw,
  Edit2,
  Trash2,
  ExternalLink,
  Power,
  Calendar,
  AlertCircle,
  CheckCircle2,
  BarChart3,
  X,
  Upload,
  Image as ImageIcon,
  Sparkles,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import Switch from "@/components/ui/Switch";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";

export default function BannersPage() {
  const [banners, setBanners] = useState<PromotionalBanner[]>([]);
  const [analytics, setAnalytics] = useState<BannerAnalyticsSummary | null>(null);
  const [period, setPeriod] = useState<string>("30d");
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [feedSettings, setFeedSettings] = useState<HomeFeedSettings | null>(null);
  const [updatingSettings, setUpdatingSettings] = useState<boolean>(false);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" } | null>(null);

  // Modal states
  const [isFormOpen, setIsFormOpen] = useState<boolean>(false);
  const [editingBanner, setEditingBanner] = useState<PromotionalBanner | null>(null);
  const [analyticsBanner, setAnalyticsBanner] = useState<PromotionalBanner | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<PromotionalBanner | null>(null);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [isUploading, setIsUploading] = useState<boolean>(false);

  // Form fields
  const [formTitle, setFormTitle] = useState<string>("");
  const [formMediaUrl, setFormMediaUrl] = useState<string>("");
  const [formMediaType, setFormMediaType] = useState<string>("image");
  const [formDestinationUrl, setFormDestinationUrl] = useState<string>("");
  const [formIsActive, setFormIsActive] = useState<boolean>(true);
  const [formStartTime, setFormStartTime] = useState<string>("");
  const [formEndTime, setFormEndTime] = useState<string>("");
  const [formError, setFormError] = useState<string | null>(null);

  const fetchBannersAndAnalytics = async (selectedPeriod = period) => {
    setLoading(true);
    setError(null);
    try {
      const [bannersRes, analyticsRes, settingsRes] = await Promise.allSettled([
        bannerApi.list(),
        bannerApi.getAnalytics(selectedPeriod),
        homeSettingsApi.get(),
      ]);

      if (bannersRes.status === "fulfilled") {
        setBanners(bannersRes.value.data || []);
      } else {
        setError(formatApiError(bannersRes.reason, "Failed to load promotional banners."));
      }

      if (analyticsRes.status === "fulfilled") {
        setAnalytics(analyticsRes.value.data);
      }

      if (settingsRes.status === "fulfilled") {
        setFeedSettings(settingsRes.value.data);
      }
    } catch (err: any) {
      setError(formatApiError(err, "An unexpected error occurred."));
    } finally {
      setLoading(false);
    }
  };

  const handleToggleGlobalBanners = async (enabled: boolean) => {
    if (!feedSettings) return;
    setUpdatingSettings(true);
    try {
      const res = await homeSettingsApi.update({ banners_enabled: enabled });
      setFeedSettings(res.data);
      setToast({
        message: `Global promotional banners ${enabled ? "enabled" : "disabled"}.`,
        type: "success",
      });
    } catch (err) {
      setToast({
        message: formatApiError(err, "Failed to update banner switch."),
        type: "error",
      });
    } finally {
      setUpdatingSettings(false);
    }
  };

  const handleUpdateFrequency = async (freq: number) => {
    if (!feedSettings) return;
    setUpdatingSettings(true);
    try {
      const res = await homeSettingsApi.update({ banner_placement_frequency: freq });
      setFeedSettings(res.data);
      setToast({
        message: `Banner frequency set to every ${freq} characters.`,
        type: "success",
      });
    } catch (err) {
      setToast({
        message: formatApiError(err, "Failed to update frequency."),
        type: "error",
      });
    } finally {
      setUpdatingSettings(false);
    }
  };

  useEffect(() => {
    fetchBannersAndAnalytics(period);
  }, [period]);

/** Convert ISO UTC timestamp from backend to YYYY-MM-DDTHH:mm in browser local time */
function toLocalDatetimeInputValue(isoStr?: string | null): string {
  if (!isoStr || !isoStr.trim()) return "";
  const d = new Date(isoStr);
  if (isNaN(d.getTime())) return "";
  const pad = (n: number) => n.toString().padStart(2, "0");
  const year = d.getFullYear();
  const month = pad(d.getMonth() + 1);
  const day = pad(d.getDate());
  const hours = pad(d.getHours());
  const minutes = pad(d.getMinutes());
  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

/** Convert local datetime-local input value to ISO UTC string for backend */
function toUtcIsoString(localDateTimeStr?: string | null): string | null {
  if (!localDateTimeStr || !localDateTimeStr.trim()) return null;
  const d = new Date(localDateTimeStr);
  if (isNaN(d.getTime())) return null;
  return d.toISOString();
}

/** Safely parse server date string guaranteeing UTC interpretation if unflagged */
function parseServerDate(dateStr?: string | null): Date | null {
  if (!dateStr || !dateStr.trim()) return null;
  const normalized = dateStr.endsWith("Z") || /[+-]\d{2}:\d{2}$/.test(dateStr)
    ? dateStr
    : `${dateStr}Z`;
  const d = new Date(normalized);
  return isNaN(d.getTime()) ? null : d;
}

  const openCreateModal = () => {
    setEditingBanner(null);
    setFormTitle("");
    setFormMediaUrl("");
    setFormMediaType("image");
    setFormDestinationUrl("");
    setFormIsActive(true);
    setFormStartTime("");
    setFormEndTime("");
    setFormError(null);
    setIsFormOpen(true);
  };

  const openEditModal = (b: PromotionalBanner) => {
    setEditingBanner(b);
    setFormTitle(b.title);
    setFormMediaUrl(b.media_url);
    setFormMediaType(b.media_type || "image");
    setFormDestinationUrl(b.destination_url);
    setFormIsActive(b.is_active);
    setFormStartTime(toLocalDatetimeInputValue(b.start_time));
    setFormEndTime(toLocalDatetimeInputValue(b.end_time));
    setFormError(null);
    setIsFormOpen(true);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Detect format
    const isGif = file.type === "image/gif" || file.name.toLowerCase().endsWith(".gif");
    setFormMediaType(isGif ? "gif" : "image");

    setIsUploading(true);
    setFormError(null);
    try {
      const res = await bannerApi.uploadMedia(file);
      if (res.data?.url) {
        setFormMediaUrl(res.data.url);
        setToast({ message: "Media uploaded successfully!", type: "success" });
      }
    } catch (err: any) {
      setFormError(formatApiError(err, "Failed to upload image file."));
    } finally {
      setIsUploading(false);
    }
  };

  const handleFormSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    // 1. Client-side Validations
    if (!formTitle.trim()) {
      setFormError("Banner title is required.");
      return;
    }
    if (!formMediaUrl.trim()) {
      setFormError("Media URL is required. Enter a URL or upload an image.");
      return;
    }
    if (!/^https?:\/\//i.test(formMediaUrl.trim())) {
      setFormError("Media URL must begin with http:// or https://");
      return;
    }
    if (!formDestinationUrl.trim()) {
      setFormError("Destination URL is required.");
      return;
    }
    if (!/^https?:\/\//i.test(formDestinationUrl.trim())) {
      setFormError("Destination URL must begin with http:// or https:// (Dangerous schemes are rejected).");
      return;
    }

    const startIso = toUtcIsoString(formStartTime);
    const endIso = toUtcIsoString(formEndTime);

    if (startIso && endIso && new Date(endIso).getTime() <= new Date(startIso).getTime()) {
      setFormError("End date must be strictly after the start date.");
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = {
        title: formTitle.trim(),
        media_url: formMediaUrl.trim(),
        media_type: formMediaType,
        destination_url: formDestinationUrl.trim(),
        is_active: formIsActive,
        start_time: startIso,
        end_time: endIso,
      };

      if (editingBanner) {
        await bannerApi.update(editingBanner.id, payload);
        setToast({ message: `Banner "${payload.title}" updated successfully.`, type: "success" });
      } else {
        await bannerApi.create(payload);
        setToast({ message: `Banner "${payload.title}" created successfully.`, type: "success" });
      }

      setIsFormOpen(false);
      fetchBannersAndAnalytics();
    } catch (err: any) {
      setFormError(formatApiError(err, "Failed to save promotional banner."));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleToggleActive = async (b: PromotionalBanner) => {
    try {
      await bannerApi.toggle(b.id);
      setToast({
        message: `Banner "${b.title}" is now ${!b.is_active ? "active" : "inactive"}.`,
        type: "success",
      });
      fetchBannersAndAnalytics();
    } catch (err: any) {
      setToast({ message: formatApiError(err, "Failed to toggle banner status."), type: "error" });
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    try {
      await bannerApi.delete(deleteTarget.id);
      setToast({ message: `Banner "${deleteTarget.title}" deleted.`, type: "success" });
      setDeleteTarget(null);
      fetchBannersAndAnalytics();
    } catch (err: any) {
      setToast({ message: formatApiError(err, "Failed to delete banner."), type: "error" });
    }
  };

  // Schedule status helper with accurate server UTC parsing
  const getScheduleStatus = (b: PromotionalBanner): { label: string; variant: "success" | "warning" | "destructive" | "muted" } => {
    if (!b.is_active) {
      return { label: "Inactive", variant: "muted" };
    }
    const now = new Date().getTime();
    const start = parseServerDate(b.start_time);
    const end = parseServerDate(b.end_time);

    if (start && start.getTime() > now) {
      return { label: "Scheduled", variant: "warning" };
    }
    if (end && end.getTime() < now) {
      return { label: "Expired", variant: "destructive" };
    }
    return { label: "Live", variant: "success" };
  };

  return (
    <div className="space-y-8 p-6 max-w-7xl mx-auto">
      {/* Toast Notification */}
      {toast && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(null)}
        />
      )}

      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-border/40 pb-6">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-primary/10 border border-primary/20 rounded-xl text-primary shadow-sm shadow-primary/10">
              <Megaphone className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-foreground">
                Promotional Banners
              </h1>
              <p className="text-sm text-muted-foreground mt-0.5">
                Manage Lashara in-app discovery promotions, scheduling, media assets, and CTR telemetry.
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 sm:gap-3 w-full md:w-auto justify-between md:justify-end">
          {/* Period selector */}
          <div className="flex items-center bg-card border border-border/60 rounded-xl p-1 shadow-sm overflow-x-auto max-w-full">
            {["today", "7d", "30d", "12m", "all"].map((p) => (
              <button
                key={p}
                onClick={() => setPeriod(p)}
                className={`px-2.5 sm:px-3 py-1 text-xs font-semibold rounded-lg transition-all whitespace-nowrap ${
                  period === p
                    ? "bg-primary text-primary-foreground shadow-sm shadow-primary/20"
                    : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
                }`}
              >
                {p.toUpperCase()}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 sm:gap-2.5 flex-shrink-0">
            <Button
              onClick={() => fetchBannersAndAnalytics()}
              variant="outline"
              size="sm"
              loading={loading}
              icon={<RefreshCw className="w-3.5 h-3.5" />}
              className="whitespace-nowrap"
            >
              Refresh
            </Button>

            <Button
              onClick={openCreateModal}
              variant="primary"
              size="sm"
              icon={<Plus className="w-3.5 h-3.5" />}
              className="whitespace-nowrap"
            >
              Create Banner
            </Button>
          </div>
        </div>
      </div>

      {/* Global Banner Switch & Placement Controls */}
      {feedSettings && (
        <div className="bg-card border border-border/70 rounded-2xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className={`p-2.5 rounded-xl ${feedSettings.banners_enabled ? "bg-emerald-500/10 text-emerald-500" : "bg-destructive/10 text-destructive"}`}>
              <Power className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-foreground">Global Banner Master Switch</span>
                <Badge variant={feedSettings.banners_enabled ? "default" : "destructive"}>
                  {feedSettings.banners_enabled ? "ACTIVE IN MOBILE" : "DISABLED GLOBALLY"}
                </Badge>
              </div>
              <p className="text-xs text-muted-foreground mt-0.5">
                {feedSettings.banners_enabled
                  ? "Banners are currently served to mobile clients in the Home discovery feed."
                  : "All in-feed promotional banners are hidden in Flutter mobile app."}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-muted-foreground">Frequency:</span>
              <select
                value={feedSettings.banner_placement_frequency}
                disabled={updatingSettings || !feedSettings.banners_enabled}
                onChange={(e) => handleUpdateFrequency(Number(e.target.value))}
                className="bg-muted text-foreground text-xs rounded-lg px-2.5 py-1.5 border border-border/60 focus:outline-none focus:ring-1 focus:ring-primary"
              >
                {[2, 4, 6, 8, 10, 12, 16, 20].map((num) => (
                  <option key={num} value={num}>
                    Every {num} characters
                  </option>
                ))}
              </select>
            </div>

            <Switch
              checked={feedSettings.banners_enabled}
              onChange={handleToggleGlobalBanners}
              disabled={updatingSettings}
            />
          </div>
        </div>
      )}

      {/* Analytics KPI Overview */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Impressions */}
        <div className="bg-card border border-border/50 rounded-2xl p-5 shadow-sm hover:border-primary/30 transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Total Impressions
            </span>
            <div className="p-2 rounded-xl bg-blue-500/10 text-blue-500">
              <Eye className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-black tracking-tight text-foreground">
              {analytics ? analytics.total_impressions.toLocaleString() : "0"}
            </span>
            <span className="text-xs text-muted-foreground ml-2">in ({period})</span>
          </div>
        </div>

        {/* Clicks */}
        <div className="bg-card border border-border/50 rounded-2xl p-5 shadow-sm hover:border-primary/30 transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Total Clicks
            </span>
            <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-500">
              <MousePointerClick className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-black tracking-tight text-foreground">
              {analytics ? analytics.total_clicks.toLocaleString() : "0"}
            </span>
            <span className="text-xs text-muted-foreground ml-2">in ({period})</span>
          </div>
        </div>

        {/* Average CTR */}
        <div className="bg-card border border-border/50 rounded-2xl p-5 shadow-sm hover:border-primary/30 transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Overall CTR
            </span>
            <div className="p-2 rounded-xl bg-amber-500/10 text-amber-500">
              <Percent className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-black tracking-tight text-foreground">
              {analytics ? `${analytics.average_ctr.toFixed(2)}%` : "0.00%"}
            </span>
            <span className="text-xs text-muted-foreground ml-2">conversion</span>
          </div>
        </div>

        {/* Active Campaigns */}
        <div className="bg-card border border-border/50 rounded-2xl p-5 shadow-sm hover:border-primary/30 transition-all">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Active Campaigns
            </span>
            <div className="p-2 rounded-xl bg-purple-500/10 text-purple-500">
              <Sparkles className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-black tracking-tight text-foreground">
              {banners.filter((b) => b.is_active).length}
            </span>
            <span className="text-xs text-muted-foreground ml-2">of {banners.length} total</span>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="bg-card border border-border/60 rounded-2xl shadow-sm overflow-hidden">
        <div className="p-5 border-b border-border/40 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-foreground">Active & Scheduled Banners</h2>
            <p className="text-xs text-muted-foreground mt-0.5">
              Promotions displayed interleaved after every 4 character discovery cards in Flutter mobile client.
            </p>
          </div>
          <span className="text-xs font-medium px-2.5 py-1 bg-muted rounded-lg text-muted-foreground">
            {banners.length} {banners.length === 1 ? "campaign" : "campaigns"}
          </span>
        </div>

        {/* Error State */}
        {error && (
          <div className="p-6 text-center">
            <div className="inline-flex items-center justify-center p-3 bg-destructive/10 text-destructive rounded-full mb-3">
              <AlertCircle className="w-6 h-6" />
            </div>
            <h3 className="text-sm font-semibold text-foreground">Unable to load banners</h3>
            <p className="text-xs text-muted-foreground max-w-md mx-auto mt-1">{error}</p>
            <Button
              onClick={() => fetchBannersAndAnalytics()}
              variant="outline"
              size="sm"
              loading={loading}
              icon={<RefreshCw className="w-3.5 h-3.5" />}
              className="mt-4"
            >
              Try Again
            </Button>
          </div>
        )}

        {/* Loading State */}
        {loading && !error && (
          <div className="p-12 text-center space-y-4">
            <RefreshCw className="w-8 h-8 animate-spin mx-auto text-primary" />
            <p className="text-xs font-medium text-muted-foreground">Loading promotional banners...</p>
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && banners.length === 0 && (
          <div className="p-12 text-center max-w-md mx-auto">
            <div className="w-12 h-12 rounded-2xl bg-primary/10 text-primary flex items-center justify-center mx-auto mb-4 border border-primary/20">
              <Megaphone className="w-6 h-6" />
            </div>
            <h3 className="text-base font-semibold text-foreground">No Promotional Banners</h3>
            <p className="text-xs text-muted-foreground mt-1 mb-6">
              Create your first promotional banner to engage mobile users with in-app announcements, events, or VIP upgrades.
            </p>
            <Button
              onClick={openCreateModal}
              variant="primary"
              size="sm"
              icon={<Plus className="w-3.5 h-3.5" />}
            >
              Create First Banner
            </Button>
          </div>
        )}

        {/* Table View */}
        {!loading && !error && banners.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-muted/40 border-b border-border/40 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                <tr>
                  <th className="px-5 py-3.5">Preview & Title</th>
                  <th className="px-4 py-3.5">Type</th>
                  <th className="px-4 py-3.5">Schedule & Status</th>
                  <th className="px-4 py-3.5 text-right">Impressions</th>
                  <th className="px-4 py-3.5 text-right">Clicks</th>
                  <th className="px-4 py-3.5 text-right">CTR</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40 font-normal">
                {banners.map((banner) => {
                  const schedule = getScheduleStatus(banner);
                  return (
                    <tr
                      key={banner.id}
                      className="hover:bg-muted/30 transition-colors group"
                    >
                      {/* Preview & Title */}
                      <td className="px-5 py-4">
                        <div className="flex items-center gap-3.5">
                          <div className="relative w-16 h-10 rounded-lg overflow-hidden bg-muted border border-border/60 flex-shrink-0 shadow-sm">
                            <img
                              src={banner.media_url}
                              alt={banner.title}
                              className="w-full h-full object-cover"
                              onError={(e) => {
                                (e.target as HTMLElement).style.display = "none";
                              }}
                            />
                            {banner.media_type === "gif" && (
                              <span className="absolute bottom-1 right-1 px-1 py-0.2 bg-black/70 text-[9px] font-bold text-white rounded">
                                GIF
                              </span>
                            )}
                          </div>
                          <div className="min-w-0">
                            <div className="font-semibold text-foreground truncate max-w-xs">
                              {banner.title}
                            </div>
                            <a
                              href={banner.destination_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-xs text-muted-foreground hover:text-primary flex items-center gap-1 mt-0.5 truncate max-w-xs transition-colors"
                            >
                              <span className="truncate">{banner.destination_url}</span>
                              <ExternalLink className="w-3 h-3 flex-shrink-0" />
                            </a>
                          </div>
                        </div>
                      </td>

                      {/* Media Type */}
                      <td className="px-4 py-4">
                        <Badge variant="default" className="text-[11px] uppercase font-mono">
                          {banner.media_type || "image"}
                        </Badge>
                      </td>

                      {/* Schedule & Status */}
                      <td className="px-4 py-4">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <Badge variant={schedule.variant} className="text-[11px]">
                              {schedule.label}
                            </Badge>
                            <Switch
                              checked={banner.is_active}
                              onChange={() => handleToggleActive(banner)}
                              aria-label="Toggle banner active"
                            />
                          </div>
                          {(banner.start_time || banner.end_time) ? (
                            <div className="text-[11px] text-muted-foreground flex items-center gap-1">
                              <Calendar className="w-3 h-3 text-muted-foreground/70" />
                              <span>
                                {banner.start_time
                                  ? new Date(banner.start_time).toLocaleString(undefined, {
                                      month: "short",
                                      day: "numeric",
                                      hour: "2-digit",
                                      minute: "2-digit",
                                    })
                                  : "Now"}
                                {" → "}
                                {banner.end_time
                                  ? new Date(banner.end_time).toLocaleString(undefined, {
                                      month: "short",
                                      day: "numeric",
                                      hour: "2-digit",
                                      minute: "2-digit",
                                    })
                                  : "Evergreen"}
                              </span>
                            </div>
                          ) : (
                            <span className="text-[11px] text-muted-foreground">Always active</span>
                          )}
                        </div>
                      </td>

                      {/* Impressions */}
                      <td className="px-4 py-4 text-right font-mono font-medium text-foreground">
                        {(banner.impressions_count ?? 0).toLocaleString()}
                      </td>

                      {/* Clicks */}
                      <td className="px-4 py-4 text-right font-mono font-medium text-foreground">
                        {(banner.clicks_count ?? 0).toLocaleString()}
                      </td>

                      {/* CTR */}
                      <td className="px-4 py-4 text-right">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-mono font-semibold ${
                            (banner.ctr ?? 0) >= 10
                              ? "bg-emerald-500/10 text-emerald-500 border border-emerald-500/20"
                              : (banner.ctr ?? 0) >= 3
                              ? "bg-blue-500/10 text-blue-500 border border-blue-500/20"
                              : "bg-muted text-muted-foreground"
                          }`}
                        >
                          {(banner.ctr ?? 0).toFixed(2)}%
                        </span>
                      </td>

                      {/* Actions */}
                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={() => setAnalyticsBanner(banner)}
                            className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                            title="View Analytics"
                          >
                            <BarChart3 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => openEditModal(banner)}
                            className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted transition-colors"
                            title="Edit Banner"
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => setDeleteTarget(banner)}
                            className="p-1.5 rounded-lg text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-colors"
                            title="Delete Banner"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Create / Edit Modal */}
      {isFormOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="bg-card border border-border/80 rounded-2xl max-w-xl w-full p-6 shadow-2xl space-y-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-border/40 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 bg-primary/10 text-primary rounded-xl">
                  <Megaphone className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-foreground">
                    {editingBanner ? "Edit Promotional Banner" : "Create Promotional Banner"}
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Configure media asset, destination link, and campaign duration.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setIsFormOpen(false)}
                className="p-1.5 text-muted-foreground hover:text-foreground rounded-lg hover:bg-muted"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {formError && (
              <div className="p-3.5 bg-destructive/10 border border-destructive/20 rounded-xl text-destructive text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleFormSubmit} className="space-y-4">
              {/* Title */}
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1.5">
                  Campaign Title <span className="text-destructive">*</span>
                </label>
                <input
                  type="text"
                  required
                  maxLength={255}
                  value={formTitle}
                  onChange={(e) => setFormTitle(e.target.value)}
                  placeholder="e.g. Summer VIP Upgrade 50% Off"
                  className="w-full bg-background border border-border rounded-xl px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                />
              </div>

              {/* Media URL & Upload */}
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs font-semibold text-foreground">
                    Media URL / Upload <span className="text-destructive">*</span>
                  </label>
                  <label className="cursor-pointer text-xs font-semibold text-primary hover:underline flex items-center gap-1">
                    <Upload className="w-3.5 h-3.5" />
                    <span>Upload File</span>
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp,image/gif"
                      className="hidden"
                      onChange={handleFileUpload}
                      disabled={isUploading}
                    />
                  </label>
                </div>
                <input
                  type="url"
                  required
                  value={formMediaUrl}
                  onChange={(e) => setFormMediaUrl(e.target.value)}
                  placeholder="https://cdn.example.com/banner.png or .gif"
                  className="w-full bg-background border border-border rounded-xl px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                />
                {isUploading && (
                  <p className="text-xs text-primary mt-1.5 flex items-center gap-1">
                    <RefreshCw className="w-3 h-3 animate-spin" />
                    Uploading media to storage...
                  </p>
                )}

                {/* Preview Thumbnail */}
                {formMediaUrl && (
                  <div className="mt-3 p-3 bg-muted/40 border border-border/40 rounded-xl flex items-center gap-3">
                    <div className="w-20 h-12 bg-black/40 rounded-lg overflow-hidden flex-shrink-0 border border-border/60">
                      <img
                        src={formMediaUrl}
                        alt="Preview"
                        className="w-full h-full object-cover"
                        onError={(e) => {
                          (e.target as HTMLElement).style.display = "none";
                        }}
                      />
                    </div>
                    <div className="text-xs text-muted-foreground truncate">
                      <p className="font-semibold text-foreground">Media Preview</p>
                      <p className="truncate text-[11px]">{formMediaUrl}</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Media Type & Active Status */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-foreground mb-1.5">
                    Media Format
                  </label>
                  <select
                    value={formMediaType}
                    onChange={(e) => setFormMediaType(e.target.value)}
                    className="w-full bg-background border border-border rounded-xl px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                  >
                    <option value="image">Static Image (PNG, JPG, WebP)</option>
                    <option value="gif">Animated GIF</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-foreground mb-1.5">
                    Campaign Status
                  </label>
                  <div className="flex items-center gap-3 h-[42px] px-3.5 bg-background border border-border rounded-xl">
                    <Switch
                      checked={formIsActive}
                      onChange={setFormIsActive}
                      aria-label="Active status switch"
                    />
                    <span className="text-xs font-medium text-foreground">
                      {formIsActive ? "Active" : "Inactive"}
                    </span>
                  </div>
                </div>
              </div>

              {/* Destination URL */}
              <div>
                <label className="block text-xs font-semibold text-foreground mb-1.5">
                  Destination URL <span className="text-destructive">*</span>
                </label>
                <input
                  type="url"
                  required
                  value={formDestinationUrl}
                  onChange={(e) => setFormDestinationUrl(e.target.value)}
                  placeholder="https://lashara.app/vip-upgrade or external link"
                  className="w-full bg-background border border-border rounded-xl px-3.5 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                />
                <p className="text-[11px] text-muted-foreground mt-1">
                  Target URL opened when a mobile user taps the banner card.
                </p>
              </div>

              {/* Scheduling Dates */}
              <div className="pt-3 border-t border-border/40 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-foreground">
                    Campaign Schedule (Local Time)
                  </span>
                  {(formStartTime || formEndTime) && (
                    <button
                      type="button"
                      onClick={() => {
                        setFormStartTime("");
                        setFormEndTime("");
                      }}
                      className="text-[11px] text-primary hover:underline"
                    >
                      Clear Dates (Always Active)
                    </button>
                  )}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[11px] font-medium text-muted-foreground mb-1">
                      Start Date & Time (Optional)
                    </label>
                    <input
                      type="datetime-local"
                      value={formStartTime}
                      onChange={(e) => setFormStartTime(e.target.value)}
                      className="w-full bg-background border border-border rounded-xl px-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                    />
                    <p className="text-[10px] text-muted-foreground mt-0.5">Leave blank to start immediately</p>
                  </div>

                  <div>
                    <label className="block text-[11px] font-medium text-muted-foreground mb-1">
                      End Date & Time (Optional)
                    </label>
                    <input
                      type="datetime-local"
                      value={formEndTime}
                      onChange={(e) => setFormEndTime(e.target.value)}
                      className="w-full bg-background border border-border rounded-xl px-3 py-2 text-xs text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40"
                    />
                    <p className="text-[10px] text-muted-foreground mt-0.5">Leave blank for no expiration</p>
                  </div>
                </div>
              </div>

              {/* Submit Buttons */}
              <div className="flex items-center justify-end gap-3 pt-4 border-t border-border/40">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setIsFormOpen(false)}
                  disabled={isSubmitting}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="primary"
                  size="sm"
                  loading={isSubmitting}
                  disabled={isUploading}
                >
                  {editingBanner ? "Save Changes" : "Publish Banner"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Analytics Modal */}
      {analyticsBanner && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 animate-in fade-in">
          <div className="bg-card border border-border/80 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-6">
            <div className="flex items-center justify-between border-b border-border/40 pb-4">
              <div className="flex items-center gap-2.5">
                <div className="p-2 bg-primary/10 text-primary rounded-xl">
                  <BarChart3 className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-foreground truncate max-w-xs">
                    {analyticsBanner.title}
                  </h3>
                  <p className="text-xs text-muted-foreground">Banner Performance Metrics</p>
                </div>
              </div>
              <button
                onClick={() => setAnalyticsBanner(null)}
                className="p-1.5 text-muted-foreground hover:text-foreground rounded-lg hover:bg-muted"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-4 bg-muted/40 rounded-xl border border-border/40">
                <div className="text-xs text-muted-foreground font-semibold uppercase">Impressions</div>
                <div className="text-xl font-bold text-foreground mt-1">
                  {(analyticsBanner.impressions_count ?? 0).toLocaleString()}
                </div>
              </div>
              <div className="p-4 bg-muted/40 rounded-xl border border-border/40">
                <div className="text-xs text-muted-foreground font-semibold uppercase">Clicks</div>
                <div className="text-xl font-bold text-foreground mt-1">
                  {(analyticsBanner.clicks_count ?? 0).toLocaleString()}
                </div>
              </div>
              <div className="p-4 bg-muted/40 rounded-xl border border-border/40">
                <div className="text-xs text-muted-foreground font-semibold uppercase">CTR</div>
                <div className="text-xl font-bold text-primary mt-1">
                  {(analyticsBanner.ctr ?? 0).toFixed(2)}%
                </div>
              </div>
            </div>

            <div className="space-y-2 text-xs text-muted-foreground">
              <div className="flex justify-between py-1 border-b border-border/40">
                <span>Media Format:</span>
                <span className="font-semibold text-foreground uppercase">{analyticsBanner.media_type}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-border/40">
                <span>Created At:</span>
                <span className="font-semibold text-foreground">
                  {new Date(analyticsBanner.created_at).toLocaleDateString()}
                </span>
              </div>
              <div className="flex justify-between py-1 border-b border-border/40">
                <span>Destination:</span>
                <a
                  href={analyticsBanner.destination_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-semibold text-primary hover:underline truncate max-w-[220px]"
                >
                  {analyticsBanner.destination_url}
                </a>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setAnalyticsBanner(null)}
                className="rounded-xl"
              >
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation */}
      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        title="Delete Promotional Banner"
        description={`Are you sure you want to delete "${deleteTarget?.title}"? All associated impression and click telemetry events will be permanently removed.`}
        confirmText="Delete Banner"
        onConfirm={handleDeleteConfirm}
        onClose={() => setDeleteTarget(null)}
      />
    </div>
  );
}
