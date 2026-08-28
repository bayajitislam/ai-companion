"use client";

import { useEffect, useState, useCallback } from "react";
import { homeSettingsApi, HomeFeedSettings, formatApiError } from "@/lib/api";

export default function HomeFeedPage() {
  const [settings, setSettings] = useState<HomeFeedSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchSettings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await homeSettingsApi.get();
      setSettings(res.data);
    } catch (err) {
      setError(formatApiError(err, "Failed to load Home Feed settings."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  const handleToggle = async (
    field: keyof HomeFeedSettings,
    value: boolean
  ) => {
    if (!settings) return;
    const prev = settings;
    setSettings({ ...settings, [field]: value });
    setSuccessMsg(null);
    setError(null);
    try {
      const res = await homeSettingsApi.update({ [field]: value } as any);
      setSettings(res.data);
      setSuccessMsg("Settings updated.");
    } catch (err) {
      setSettings(prev);
      setError(formatApiError(err, "Failed to update setting."));
    }
  };

  const handleNumericUpdate = async (
    field: keyof HomeFeedSettings,
    value: number
  ) => {
    if (!settings) return;
    setSaving(true);
    setSuccessMsg(null);
    setError(null);
    try {
      const res = await homeSettingsApi.update({ [field]: value } as any);
      setSettings(res.data);
      setSuccessMsg("Settings updated.");
    } catch (err) {
      setError(formatApiError(err, "Failed to update setting."));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div style={styles.page}>
        <div style={styles.loadingState}>
          <div style={styles.spinner} />
          <span style={styles.loadingText}>Loading Home Feed settings…</span>
        </div>
      </div>
    );
  }

  if (!settings) {
    return (
      <div style={styles.page}>
        <div style={styles.errorBanner}>{error || "Failed to load settings."}</div>
      </div>
    );
  }

  return (
    <div style={styles.page}>
      <div style={styles.header}>
        <div>
          <h1 style={styles.title}>Home Feed Settings</h1>
          <p style={styles.subtitle}>
            Configure the recommendation engine, featured characters, and
            promotional banner behaviour for the mobile Home screen.
          </p>
        </div>
      </div>

      {error && <div style={styles.errorBanner}>{error}</div>}
      {successMsg && <div style={styles.successBanner}>{successMsg}</div>}

      {/* ─── Recommendation Engine ─────────────────────────────── */}
      <Section title="Recommendation Engine" icon="🧠">
        <SettingRow
          label="Personalized Recommendations"
          description="When ON the feed uses the weighted-scoring recommendation engine. When OFF the feed falls back to deterministic created_at DESC ordering."
        >
          <Toggle
            id="rec-enabled"
            enabled={settings.recommendations_enabled}
            onChange={(v) => handleToggle("recommendations_enabled", v)}
          />
        </SettingRow>

        <SettingRow
          label="Exploration %"
          description="Percentage of feed slots reserved for exploration (diverse, under-served characters). Range: 0–50%."
        >
          <NumericSelect
            id="exploration-pct"
            value={settings.exploration_pct}
            options={[0, 5, 10, 15, 20, 25, 30, 40, 50]}
            suffix="%"
            disabled={saving}
            onChange={(v) => handleNumericUpdate("exploration_pct", v)}
          />
        </SettingRow>

        <SettingRow
          label="Recently Shown Cooldown"
          description="How long before a character that has already been shown can reappear in the feed."
        >
          <NumericSelect
            id="cooldown-hours"
            value={settings.recently_shown_cooldown_hours}
            options={[1, 6, 12, 24, 48, 72, 168]}
            suffix="h"
            disabled={saving}
            onChange={(v) =>
              handleNumericUpdate("recently_shown_cooldown_hours", v)
            }
          />
        </SettingRow>
      </Section>

      {/* ─── Featured Characters ──────────────────────────────── */}
      <Section title="Admin-Curated First Page" icon="⭐">
        <SettingRow
          label="Featured Characters Enabled"
          description="When ON the first page of the Home feed shows the admin-configured featured characters in the configured order before the recommendation engine results."
        >
          <Toggle
            id="featured-enabled"
            enabled={settings.featured_characters_enabled}
            onChange={(v) => handleToggle("featured_characters_enabled", v)}
          />
        </SettingRow>
        <div style={styles.infoBox}>
          <span style={styles.infoIcon}>ℹ️</span>
          Manage the featured character list and order from the{" "}
          <a href="/characters" style={styles.inlineLink}>
            Characters
          </a>{" "}
          page.
        </div>
      </Section>

      {/* ─── Promotional Banners ─────────────────────────────── */}
      <Section title="Promotional Banners" icon="📣">
        <SettingRow
          label="Banner System"
          description="Global master switch. When OFF no banner slots appear in Flutter regardless of individual banner active status."
        >
          <Toggle
            id="banners-enabled"
            enabled={settings.banners_enabled}
            onChange={(v) => handleToggle("banners_enabled", v)}
          />
        </SettingRow>

        <SettingRow
          label="Banner Placement Frequency"
          description="A full-width promotional banner is inserted after every N characters in the feed. Range: 2–20 characters."
        >
          <NumericSelect
            id="banner-frequency"
            value={settings.banner_placement_frequency}
            options={[2, 4, 6, 8, 10, 12, 16, 20]}
            suffix=" characters"
            disabled={saving || !settings.banners_enabled}
            onChange={(v) => handleNumericUpdate("banner_placement_frequency", v)}
          />
        </SettingRow>

        <div style={styles.infoBox}>
          <span style={styles.infoIcon}>ℹ️</span>
          Create, edit, and view analytics for individual banners on the{" "}
          <a href="/banners" style={styles.inlineLink}>
            Promo Banners
          </a>{" "}
          page.
        </div>
      </Section>
    </div>
  );
}

/* ─── Sub-components ─────────────────────────────────────────────── */

function Section({
  title,
  icon,
  children,
}: {
  title: string;
  icon: string;
  children: React.ReactNode;
}) {
  return (
    <div style={styles.section}>
      <div style={styles.sectionHeader}>
        <span style={styles.sectionIcon}>{icon}</span>
        <h2 style={styles.sectionTitle}>{title}</h2>
      </div>
      <div style={styles.sectionBody}>{children}</div>
    </div>
  );
}

function SettingRow({
  label,
  description,
  children,
}: {
  label: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <div style={styles.settingRow}>
      <div style={styles.settingLabel}>
        <span style={styles.settingName}>{label}</span>
        <span style={styles.settingDescription}>{description}</span>
      </div>
      <div style={styles.settingControl}>{children}</div>
    </div>
  );
}

function Toggle({
  id,
  enabled,
  onChange,
}: {
  id: string;
  enabled: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <button
      id={id}
      onClick={() => onChange(!enabled)}
      style={{
        ...styles.toggle,
        backgroundColor: enabled ? "#6366f1" : "#374151",
      }}
      aria-pressed={enabled}
    >
      <span
        style={{
          ...styles.toggleKnob,
          transform: enabled ? "translateX(20px)" : "translateX(2px)",
        }}
      />
      <span style={styles.toggleLabel}>{enabled ? "ON" : "OFF"}</span>
    </button>
  );
}

function NumericSelect({
  id,
  value,
  options,
  suffix,
  disabled,
  onChange,
}: {
  id: string;
  value: number;
  options: number[];
  suffix: string;
  disabled: boolean;
  onChange: (v: number) => void;
}) {
  return (
    <select
      id={id}
      value={value}
      disabled={disabled}
      onChange={(e) => onChange(Number(e.target.value))}
      style={{
        ...styles.select,
        opacity: disabled ? 0.5 : 1,
        cursor: disabled ? "not-allowed" : "pointer",
      }}
    >
      {options.map((opt) => (
        <option key={opt} value={opt}>
          {opt}
          {suffix}
        </option>
      ))}
      {!options.includes(value) && (
        <option value={value}>
          {value}
          {suffix}
        </option>
      )}
    </select>
  );
}

/* ─── Styles ─────────────────────────────────────────────────── */
const styles: Record<string, React.CSSProperties> = {
  page: {
    padding: "24px 32px",
    maxWidth: 860,
    margin: "0 auto",
  },
  header: {
    marginBottom: 28,
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
  },
  title: {
    fontSize: 26,
    fontWeight: 700,
    color: "#f9fafb",
    margin: 0,
  },
  subtitle: {
    fontSize: 14,
    color: "#9ca3af",
    marginTop: 6,
    lineHeight: 1.5,
  },
  section: {
    background: "#1f2937",
    border: "1px solid #374151",
    borderRadius: 12,
    marginBottom: 20,
    overflow: "hidden",
  },
  sectionHeader: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    padding: "16px 20px",
    borderBottom: "1px solid #374151",
    background: "#111827",
  },
  sectionIcon: { fontSize: 20 },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 600,
    color: "#e5e7eb",
    margin: 0,
  },
  sectionBody: { padding: "4px 0" },
  settingRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "16px 20px",
    borderBottom: "1px solid #1f2937",
    gap: 20,
  },
  settingLabel: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    flex: 1,
  },
  settingName: {
    fontSize: 14,
    fontWeight: 600,
    color: "#f3f4f6",
  },
  settingDescription: {
    fontSize: 12,
    color: "#6b7280",
    lineHeight: 1.5,
  },
  settingControl: { flexShrink: 0 },
  toggle: {
    position: "relative",
    display: "flex",
    alignItems: "center",
    width: 60,
    height: 28,
    borderRadius: 14,
    border: "none",
    cursor: "pointer",
    padding: 0,
    transition: "background-color 0.2s",
  },
  toggleKnob: {
    position: "absolute",
    width: 22,
    height: 22,
    borderRadius: "50%",
    background: "#fff",
    transition: "transform 0.2s",
    boxShadow: "0 1px 4px rgba(0,0,0,0.3)",
  },
  toggleLabel: {
    position: "absolute",
    right: 6,
    fontSize: 9,
    fontWeight: 700,
    color: "#fff",
    letterSpacing: 0.5,
  },
  select: {
    background: "#111827",
    color: "#f3f4f6",
    border: "1px solid #374151",
    borderRadius: 8,
    padding: "8px 12px",
    fontSize: 14,
    outline: "none",
    minWidth: 140,
  },
  infoBox: {
    display: "flex",
    alignItems: "center",
    gap: 8,
    padding: "12px 20px",
    fontSize: 12,
    color: "#9ca3af",
  },
  infoIcon: { fontSize: 14 },
  inlineLink: { color: "#818cf8", textDecoration: "none" },
  errorBanner: {
    background: "#450a0a",
    border: "1px solid #991b1b",
    borderRadius: 8,
    color: "#fca5a5",
    padding: "12px 16px",
    fontSize: 14,
    marginBottom: 16,
  },
  successBanner: {
    background: "#052e16",
    border: "1px solid #166534",
    borderRadius: 8,
    color: "#86efac",
    padding: "12px 16px",
    fontSize: 14,
    marginBottom: 16,
  },
  loadingState: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    gap: 12,
    padding: "60px 0",
  },
  spinner: {
    width: 32,
    height: 32,
    border: "3px solid #374151",
    borderTop: "3px solid #6366f1",
    borderRadius: "50%",
    animation: "spin 0.8s linear infinite",
  },
  loadingText: { color: "#9ca3af", fontSize: 14 },
};
