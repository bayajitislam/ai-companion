"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { api, Character, PopularCharacter, formatApiError } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  Sparkles,
  Plus,
  Trash2,
  RefreshCw,
  Eye,
  X,
  Star,
  Bot,
  Pencil,
  Upload,
  Image as ImageIcon,
  Film,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  TrendingUp,
  MessageSquare,
  Heart,
  ShieldAlert,
  BarChart3,
  Users,
  Check,
  Lock,
  Globe,
  Crown,
  Search,
  ExternalLink,
  Shield,
} from "lucide-react";

const DEFAULT_CATEGORIES = [
  "General",
  "Anime",
  "Childhood Friend",
  "Yandere",
  "Tsundere",
  "Sci-Fi",
  "Romance",
  "Gaming",
  "Fantasy",
  "Life Coach",
];

const REJECTION_TEMPLATES = [
  "Content violates community guidelines regarding explicit or inappropriate language.",
  "Low quality system prompt or incomplete greeting message. Please expand personality details.",
  "Copyrighted or trademarked character name, avatar image, or background lore.",
  "Duplicate character submission.",
];

function formatTimeSpent(seconds: number): string {
  if (!seconds || seconds <= 0) return "0s";
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ${seconds % 60}s`;
  const hours = Math.floor(minutes / 60);
  return `${hours}h ${minutes % 60}m`;
}

function MediaPreview({ url, type }: { url: string; type: "avatar" | "banner" }) {
  if (!url || !url.trim()) return null;
  const isGif = url.toLowerCase().includes(".gif");

  return (
    <div className="relative group rounded-xl overflow-hidden border border-indigo-500/30 bg-[var(--surface-input)] p-2">
      {type === "avatar" ? (
        <div className="flex items-center gap-3">
          <img
            src={url}
            alt="Avatar Preview"
            className="w-14 h-14 rounded-xl object-cover border border-[var(--border)] shadow-xs"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = "none";
            }}
          />
          <div className="text-[11px] space-y-1 min-w-0 flex-1">
            <Badge variant={isGif ? "premium" : "default"}>
              {isGif ? "Animated GIF" : "Static Image"}
            </Badge>
            <p className="text-[var(--muted-soft)] font-mono truncate max-w-xs">{url}</p>
          </div>
        </div>
      ) : (
        <div className="space-y-1.5">
          <div className="relative h-24 w-full rounded-lg overflow-hidden border border-[var(--border)]">
            <img
              src={url}
              alt="Banner Preview"
              className="w-full h-full object-cover"
              onError={(e) => {
                (e.target as HTMLImageElement).style.display = "none";
              }}
            />
            <div className="absolute top-2 left-2">
              <Badge variant={isGif ? "premium" : "default"}>
                {isGif ? "Animated Banner GIF" : "Header Banner Image"}
              </Badge>
            </div>
          </div>
          <p className="text-[10px] text-[var(--muted-soft)] font-mono truncate px-1">{url}</p>
        </div>
      )}
    </div>
  );
}

function AvatarDisplay({
  url,
  name,
  size = "md",
}: {
  url?: string | null;
  name: string;
  size?: "sm" | "md" | "lg" | "xl";
}) {
  const sizeClass =
    size === "sm"
      ? "w-9 h-9 text-xs"
      : size === "lg"
      ? "w-13 h-13 text-sm"
      : size === "xl"
      ? "w-20 h-20 text-xl"
      : "w-11 h-11 text-xs";

  if (url && url.trim()) {
    return (
      <img
        src={url}
        alt={name}
        className={`${sizeClass} rounded-xl object-cover border border-[var(--border)] shadow-xs flex-shrink-0`}
        onError={(e) => {
          (e.target as HTMLImageElement).style.display = "none";
        }}
      />
    );
  }
  return (
    <div
      className={`${sizeClass} rounded-xl bg-gradient-to-br from-indigo-600 to-purple-600 flex items-center justify-center font-bold text-white border border-indigo-500/20 font-mono shadow-xs flex-shrink-0`}
    >
      {name ? name.substring(0, 2).toUpperCase() : "??"}
    </div>
  );
}

export default function CharactersPage() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [pendingCharacters, setPendingCharacters] = useState<Character[]>([]);
  const [popularCharacters, setPopularCharacters] = useState<PopularCharacter[]>([]);

  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState<"public" | "private" | "pending" | "popularity" | "archived">("public");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [searchTerm, setSearchTerm] = useState("");

  // Category state
  const [customCategories, setCustomCategories] = useState<string[]>(DEFAULT_CATEGORIES);
  const [isAddingNewCategory, setIsAddingNewCategory] = useState(false);
  const [newCategoryInput, setNewCategoryInput] = useState("");

  // Modal states
  const [showModal, setShowModal] = useState(false);
  const [editingChar, setEditingChar] = useState<Character | null>(null);
  const [inspectChar, setInspectChar] = useState<Character | null>(null);

  // Moderation state
  const [rejectingChar, setRejectingChar] = useState<Character | null>(null);
  const [selectedReasonTemplate, setSelectedReasonTemplate] = useState<string>("");
  const [customReasonText, setCustomReasonText] = useState<string>("");
  const [moderatingId, setModeratingId] = useState<string | null>(null);

  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  const [dialog, setDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    confirmText: string;
    onConfirm: () => void;
  }>({ isOpen: false, title: "", description: "", confirmText: "", onConfirm: () => {} });

  // Form state
  const [name, setName] = useState("");
  const [title, setTitle] = useState("");
  const [tagline, setTagline] = useState("");
  const [description, setDescription] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [greeting, setGreeting] = useState("");
  const [category, setCategory] = useState("General");
  const [relationshipStatus, setRelationshipStatus] = useState("");
  const [personalityTagsInput, setPersonalityTagsInput] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [avatarUrlInput, setAvatarUrlInput] = useState("");
  const [bannerUrl, setBannerUrl] = useState("");
  const [bannerUrlInput, setBannerUrlInput] = useState("");
  const [isPublic, setIsPublic] = useState(true);
  const [accessLevel, setAccessLevel] = useState<"free" | "vip">("free");
  const [isFeatured, setIsFeatured] = useState(false);
  const [isActive, setIsActive] = useState(true);

  const [submitting, setSubmitting] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [uploadingBanner, setUploadingBanner] = useState(false);

  const resetForm = () => {
    setName("");
    setTitle("");
    setTagline("");
    setDescription("");
    setSystemPrompt("");
    setGreeting("");
    setCategory("General");
    setRelationshipStatus("");
    setPersonalityTagsInput("");
    setAvatarUrl("");
    setAvatarUrlInput("");
    setBannerUrl("");
    setBannerUrlInput("");
    setIsPublic(true);
    setAccessLevel("free");
    setIsFeatured(false);
    setIsActive(true);
    setIsAddingNewCategory(false);
    setNewCategoryInput("");
    setEditingChar(null);
  };

  const populateFormForEdit = (char: Character) => {
    setEditingChar(char);
    setName(char.name || "");
    setTitle(char.title || "");
    setTagline(char.tagline || "");
    setDescription(char.description || "");
    setSystemPrompt(char.system_prompt || "");
    setGreeting(char.greeting || "");
    setCategory(char.category || "General");
    setRelationshipStatus(char.relationship_status || "");
    setPersonalityTagsInput(char.personality_tags ? char.personality_tags.join(", ") : "");
    setAvatarUrl(char.avatar_url || "");
    setAvatarUrlInput(char.avatar_url || "");
    setBannerUrl(char.banner_url || "");
    setBannerUrlInput(char.banner_url || "");
    setIsPublic(char.is_public ?? true);
    const rawAccess = (char.access_level || "").toLowerCase();
    setAccessLevel(rawAccess.includes("vip") ? "vip" : "free");
    setIsFeatured(char.is_featured ?? false);
    setIsActive(char.is_active ?? true);

    if (char.category && !customCategories.includes(char.category)) {
      setCustomCategories((prev) => [...prev, char.category]);
    }

    setShowModal(true);
  };

  const fetchAllData = useCallback(async () => {
    setLoading(true);
    try {
      const [allRes, pendingRes, popRes] = await Promise.all([
        api.get("/admin/characters"),
        api.get("/admin/characters/pending"),
        api.get("/admin/characters/popularity"),
      ]);

      const fetchedChars: Character[] = allRes.data;
      setCharacters(fetchedChars);
      setPendingCharacters(pendingRes.data);
      setPopularCharacters(popRes.data);

      const dynamicCats = Array.from(
        new Set([
          ...DEFAULT_CATEGORIES,
          ...fetchedChars.map((c) => c.category).filter(Boolean),
        ])
      );
      setCustomCategories(dynamicCats);
    } catch (err: any) {
      console.error(err);
      setToast({ msg: formatApiError(err, "Failed to load character directory."), type: "error" });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAllData();
  }, [fetchAllData]);

  const handleAddNewCategory = () => {
    const trimmed = newCategoryInput.trim();
    if (!trimmed) return;
    if (!customCategories.includes(trimmed)) {
      setCustomCategories((prev) => [...prev, trimmed]);
    }
    setCategory(trimmed);
    setNewCategoryInput("");
    setIsAddingNewCategory(false);
    setToast({ msg: `New category '${trimmed}' created!`, type: "success" });
  };

  const applyAvatarUrl = () => {
    setAvatarUrl(avatarUrlInput.trim());
  };
  const applyBannerUrl = () => {
    setBannerUrl(bannerUrlInput.trim());
  };

  const handleAvatarFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingAvatar(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await api.post("/uploads/avatar", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const uploadedUrl = res.data.avatar_url || res.data.url;
      setAvatarUrl(uploadedUrl);
      setAvatarUrlInput(uploadedUrl);
      setToast({ msg: "Avatar uploaded to CDN successfully!", type: "success" });
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Avatar upload failed."), type: "error" });
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleBannerFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingBanner(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await api.post("/uploads/banner", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const uploadedUrl = res.data.banner_url || res.data.url;
      setBannerUrl(uploadedUrl);
      setBannerUrlInput(uploadedUrl);
      setToast({ msg: "Banner uploaded to CDN successfully!", type: "success" });
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Banner upload failed."), type: "error" });
    } finally {
      setUploadingBanner(false);
    }
  };

  const handleSubmitCharacter = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const tagsString = personalityTagsInput
        .split(",")
        .map((t) => t.trim())
        .filter((t) => t.length > 0)
        .join(", ");

      const payload = {
        name: name.trim(),
        title: title.trim(),
        tagline: tagline.trim() || null,
        description: description.trim() || null,
        system_prompt: systemPrompt,
        greeting: greeting || null,
        category,
        relationship_status: relationshipStatus || null,
        personality_tags: tagsString || null,
        avatar_url: avatarUrl || null,
        banner_url: bannerUrl || null,
        is_public: isPublic,
        access_level: accessLevel === "vip" ? "VIP_REQUIRED" : "FREE",
        is_featured: isFeatured,
        is_active: isActive,
      };

      if (editingChar) {
        const res = await api.put(`/admin/characters/${editingChar.id}`, payload);
        setCharacters((prev) => prev.map((c) => (c.id === editingChar.id ? { ...c, ...res.data } : c)));
        setToast({ msg: `Character '${name}' updated successfully!`, type: "success" });
      } else {
        const res = await api.post("/characters", payload);
        setCharacters((prev) => [res.data, ...prev]);
        setToast({ msg: `Character '${res.data.name}' created!`, type: "success" });
      }

      setShowModal(false);
      resetForm();
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Failed to save character."), type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleApproveCharacter = async (char: Character) => {
    setModeratingId(char.id);
    try {
      await api.put(`/admin/characters/${char.id}/moderate`, { status: "approved" });
      setToast({ msg: `Character "${char.name}" approved! Creator notified via email.`, type: "success" });
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Failed to approve character."), type: "error" });
    } finally {
      setModeratingId(null);
    }
  };

  const handleExecuteReject = async () => {
    if (!rejectingChar) return;
    const finalReason = customReasonText.trim() || selectedReasonTemplate || "Does not meet community guidelines.";
    setModeratingId(rejectingChar.id);

    try {
      await api.put(`/admin/characters/${rejectingChar.id}/moderate`, {
        status: "rejected",
        reason: finalReason,
      });
      setToast({ msg: `Character "${rejectingChar.name}" rejected. Notice sent.`, type: "success" });
      setRejectingChar(null);
      setSelectedReasonTemplate("");
      setCustomReasonText("");
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Failed to reject character."), type: "error" });
    } finally {
      setModeratingId(null);
    }
  };

  const openDeleteDialog = (char: Character) => {
    setDialog({
      isOpen: true,
      title: "Archive / Soft Delete Character",
      description: `Soft delete "${char.name}"? It will be removed from user discovery and placed in the Archived tab. Existing chat history and analytics will remain intact.`,
      confirmText: "Archive Character",
      onConfirm: () => executeDeleteCharacter(char),
    });
  };

  const executeDeleteCharacter = async (char: Character) => {
    setDeletingId(char.id);
    try {
      await api.delete(`/admin/characters/${char.id}`);
      // Immediate local state update to prevent stale cache
      setCharacters((prev) =>
        prev.map((c) => (c.id === char.id ? { ...c, is_deleted: true, is_active: false } : c))
      );
      setPendingCharacters((prev) => prev.filter((c) => c.id !== char.id));
      setToast({ msg: `"${char.name}" archived successfully.`, type: "success" });
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Failed to delete character."), type: "error" });
    } finally {
      setDeletingId(null);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const handleToggleFeatured = async (character: Character) => {
    try {
      const nextState = !character.is_featured;
      await api.put(`/admin/characters/${character.id}`, { is_featured: nextState, is_active: true });
      setCharacters((prev) =>
        prev.map((c) => (c.id === character.id ? { ...c, is_featured: nextState, is_active: true } : c))
      );
      setToast({
        msg: `${character.name} is ${nextState ? "now a featured guest waifu!" : "no longer featured."}`,
        type: "success",
      });
    } catch (err: any) {
      setToast({ msg: formatApiError(err, "Failed to update featured status."), type: "error" });
    }
  };

  // Filtered lists
  const publicCharacters = characters.filter((c) => c.is_public && !c.is_deleted);
  const privateCharacters = characters.filter((c) => !c.is_public && !c.is_deleted);
  const archivedCharacters = characters.filter((c) => c.is_deleted);
  const featuredWaifus = publicCharacters.filter((c) => c.is_featured);

  // Active display list according to current view & search & category
  const activeCatalogList =
    activeView === "public"
      ? publicCharacters
      : activeView === "private"
      ? privateCharacters
      : activeView === "archived"
      ? archivedCharacters
      : [];

  const searchedCatalog = activeCatalogList.filter((c) => {
    if (selectedCategory !== "All" && c.category !== selectedCategory) return false;
    if (!searchTerm.trim()) return true;
    const term = searchTerm.toLowerCase();
    return (
      c.name.toLowerCase().includes(term) ||
      (c.title && c.title.toLowerCase().includes(term)) ||
      (c.creator_email && c.creator_email.toLowerCase().includes(term))
    );
  });

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-6 animate-in">
      {/* ─── Header & Control Bar ────────────────────────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-[var(--border)]">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl md:text-2xl font-bold text-[var(--foreground)] tracking-tight">
              Waifu Companion Directory
            </h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20 font-mono">
              Live V2
            </span>
          </div>
          <p className="text-xs md:text-sm text-[var(--muted)] mt-1">
            Manage public waifus, inspect private user-created companions, review moderation queues, and monitor leaderboards.
          </p>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <Button
            variant="outline"
            size="sm"
            loading={loading}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
            onClick={fetchAllData}
          >
            Refresh
          </Button>

          <Button
            variant="primary"
            size="sm"
            icon={<Plus className="w-3.5 h-3.5" />}
            onClick={() => {
              resetForm();
              setShowModal(true);
            }}
          >
            Create Waifu
          </Button>
        </div>
      </div>

      {/* ─── Top Metric Overview Chips ────────────────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div
          onClick={() => setActiveView("public")}
          className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
            activeView === "public"
              ? "bg-indigo-500/10 border-indigo-500/40 shadow-xs"
              : "bg-[var(--surface-elevated)] border-[var(--border)] hover:border-[var(--border-hover)]"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] text-[var(--muted)] font-medium">Public Waifus</span>
            <Globe className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="mt-1.5 flex items-baseline justify-between">
            <span className="text-lg font-bold text-[var(--foreground)] font-mono">{publicCharacters.length}</span>
            <span className="text-[10px] text-indigo-500 font-semibold">{featuredWaifus.length} Featured</span>
          </div>
        </div>

        <div
          onClick={() => setActiveView("private")}
          className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
            activeView === "private"
              ? "bg-purple-500/10 border-purple-500/40 shadow-xs"
              : "bg-[var(--surface-elevated)] border-[var(--border)] hover:border-[var(--border-hover)]"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] text-[var(--muted)] font-medium">Private User Companions</span>
            <Lock className="w-4 h-4 text-purple-500" />
          </div>
          <div className="mt-1.5 flex items-baseline justify-between">
            <span className="text-lg font-bold text-purple-500 font-mono">{privateCharacters.length}</span>
            <span className="text-[10px] text-[var(--muted)]">User-Created</span>
          </div>
        </div>

        <div
          onClick={() => setActiveView("pending")}
          className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
            activeView === "pending"
              ? "bg-amber-500/15 border-amber-500/50 shadow-xs"
              : pendingCharacters.length > 0
              ? "bg-amber-500/10 border-amber-500/30 hover:border-amber-500/50"
              : "bg-[var(--surface-elevated)] border-[var(--border)] hover:border-[var(--border-hover)]"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-amber-500">Moderation Queue</span>
            <Clock className="w-4 h-4 text-amber-500 animate-pulse" />
          </div>
          <div className="mt-1.5 flex items-baseline justify-between">
            <span className="text-lg font-bold text-amber-500 font-mono">{pendingCharacters.length}</span>
            {pendingCharacters.length > 0 ? (
              <Badge variant="warning" dot>Action Needed</Badge>
            ) : (
              <span className="text-[10px] text-emerald-500">Clean</span>
            )}
          </div>
        </div>

        <div
          onClick={() => setActiveView("popularity")}
          className={`p-3.5 rounded-xl border transition-all cursor-pointer ${
            activeView === "popularity"
              ? "bg-emerald-500/10 border-emerald-500/40 shadow-xs"
              : "bg-[var(--surface-elevated)] border-[var(--border)] hover:border-[var(--border-hover)]"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] text-[var(--muted)] font-medium">Popularity Ranks</span>
            <TrendingUp className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-1.5 flex items-baseline justify-between">
            <span className="text-lg font-bold text-emerald-500 font-mono">{popularCharacters.length}</span>
            <span className="text-[10px] text-[var(--muted)]">Engagement</span>
          </div>
        </div>
      </div>

      {/* ─── Navigation View Tabs ────────────────────────────────────────── */}
      <div className="flex items-center p-1 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] gap-1 w-fit flex-wrap">
        <button
          onClick={() => setActiveView("public")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeView === "public"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Globe className="w-3.5 h-3.5 text-indigo-500" />
          <span>Public Catalog</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {publicCharacters.length}
          </span>
        </button>

        <button
          onClick={() => setActiveView("private")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeView === "private"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Lock className="w-3.5 h-3.5 text-purple-500" />
          <span>Private User Companions</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {privateCharacters.length}
          </span>
        </button>

        <button
          onClick={() => setActiveView("pending")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeView === "pending"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Clock className="w-3.5 h-3.5 text-amber-500" />
          <span>Review Queue</span>
          {pendingCharacters.length > 0 && (
            <span className="px-1.5 py-0.2 rounded-md bg-amber-500/20 text-[10px] font-mono text-amber-600 dark:text-amber-400 font-bold border border-amber-500/30">
              {pendingCharacters.length}
            </span>
          )}
        </button>

        <button
          onClick={() => setActiveView("popularity")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeView === "popularity"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <BarChart3 className="w-3.5 h-3.5 text-emerald-500" />
          <span>Popularity Analytics</span>
        </button>

        <button
          onClick={() => setActiveView("archived")}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
            activeView === "archived"
              ? "bg-[var(--surface-elevated)] text-[var(--foreground)] shadow-xs border border-[var(--border)]"
              : "text-[var(--muted)] hover:text-[var(--foreground)]"
          }`}
        >
          <Trash2 className="w-3.5 h-3.5 text-rose-500" />
          <span>Archived & Deleted</span>
          <span className="px-1.5 py-0.2 rounded-md bg-[var(--surface-input)] text-[10px] font-mono text-[var(--muted)] border border-[var(--border)]">
            {archivedCharacters.length}
          </span>
        </button>
      </div>

      {/* ─── VIEW 1: PUBLIC & PRIVATE & ARCHIVED CATALOG GRIDS ──────────────── */}
      {(activeView === "public" || activeView === "private" || activeView === "archived") && (
        <div className="space-y-4">
          {/* Featured Waifus Banner (on Public tab only) */}
          {activeView === "public" && featuredWaifus.length > 0 && (
            <div className="p-4 rounded-xl bg-[var(--surface-elevated)] border border-indigo-500/30 space-y-3 shadow-xs">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="primary">Featured Guest Waifus ({featuredWaifus.length})</Badge>
                  <span className="text-xs text-[var(--muted)]">Active for anonymous trial sessions</span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {featuredWaifus.map((waifu) => (
                  <div
                    key={waifu.id}
                    className="p-3 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] flex items-center justify-between gap-3"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <AvatarDisplay url={waifu.avatar_url} name={waifu.name} size="sm" />
                      <div className="min-w-0">
                        <p className="text-xs font-bold text-[var(--foreground)] truncate">{waifu.name}</p>
                        <p className="text-[10px] text-indigo-500 truncate">{waifu.title || "AI Companion"}</p>
                      </div>
                    </div>
                    <button
                      onClick={() => populateFormForEdit(waifu)}
                      className="p-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--muted)] hover:text-[var(--foreground)] transition-all shrink-0"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Search & Category Filter Toolbar */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3.5 rounded-xl bg-[var(--surface-elevated)] border border-[var(--border)] shadow-xs">
            <div className="relative w-full sm:w-80">
              <Search className="w-4 h-4 text-[var(--muted-soft)] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search characters by name or creator..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-9 pr-8 py-2 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] placeholder:text-[var(--muted-soft)] text-xs focus:border-indigo-500 outline-none transition-all"
              />
              {searchTerm && (
                <button
                  onClick={() => setSearchTerm("")}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--muted-soft)] hover:text-[var(--foreground)]"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {/* Category Pills */}
            <div className="flex items-center gap-1.5 overflow-x-auto py-1 max-w-full">
              {["All", ...customCategories].map((cat) => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                    selectedCategory === cat
                      ? "bg-indigo-600 text-white font-semibold shadow-xs"
                      : "bg-[var(--surface-input)] text-[var(--muted)] border border-[var(--border)] hover:text-[var(--foreground)]"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          {/* Characters Card Grid */}
          {loading && characters.length === 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="h-44 rounded-xl bg-[var(--surface-input)] animate-pulse" />
              ))}
            </div>
          ) : searchedCatalog.length === 0 ? (
            <EmptyState
              icon={<Bot className="w-5 h-5" />}
              title="No Characters Found"
              description="No companions match your search or filter selection."
              action={
                activeView === "public" ? (
                  <Button
                    variant="primary"
                    size="sm"
                    icon={<Plus className="w-3.5 h-3.5" />}
                    onClick={() => {
                      resetForm();
                      setShowModal(true);
                    }}
                  >
                    Create Character
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {searchedCatalog.map((c) => (
                <div
                  key={c.id}
                  className={`p-4 rounded-xl bg-[var(--surface-elevated)] border flex flex-col justify-between gap-3 transition-all shadow-xs ${
                    c.is_deleted
                      ? "border-rose-500/30 opacity-70 bg-rose-500/5"
                      : c.is_featured
                      ? "border-indigo-500/40"
                      : "border-[var(--border)] hover:border-[var(--border-hover)]"
                  }`}
                >
                  <div className="space-y-2.5">
                    {/* Top Row: Avatar & Badges */}
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-start gap-2.5 min-w-0">
                        <AvatarDisplay url={c.avatar_url} name={c.name} size="md" />
                        <div className="min-w-0">
                          <h3 className="font-bold text-sm text-[var(--foreground)] truncate">{c.name}</h3>
                          <p className="text-[11px] text-indigo-500 dark:text-indigo-400 font-medium truncate">
                            {c.title || "AI Companion"}
                          </p>
                          <p className="text-[10px] text-[var(--muted-soft)] mt-0.5 truncate">
                            By: {c.creator_email || "System Default"}
                          </p>
                        </div>
                      </div>

                      <div className="flex flex-col items-end gap-1 shrink-0">
                        {c.is_deleted ? (
                          <Badge variant="destructive">Archived</Badge>
                        ) : c.is_public ? (
                          <Badge variant="success" dot>Public</Badge>
                        ) : (
                          <Badge variant="muted"><Lock className="w-2.5 h-2.5" /> Private</Badge>
                        )}
                        <Badge variant="default">{c.category}</Badge>
                      </div>
                    </div>

                    {/* Tagline / Greeting */}
                    {c.tagline && (
                      <p className="text-xs text-[var(--muted)] line-clamp-2 italic">
                        &ldquo;{c.tagline}&rdquo;
                      </p>
                    )}

                    {/* Meta stats chips */}
                    <div className="flex items-center gap-2 pt-2 border-t border-[var(--border-subtle)] text-[11px] text-[var(--muted)]">
                      {c.access_level === "vip" ? (
                        <span className="text-amber-500 font-semibold flex items-center gap-1">
                          <Crown className="w-3 h-3" /> VIP Only
                        </span>
                      ) : (
                        <span>Free Access</span>
                      )}
                      <span>•</span>
                      <span>{c.is_active ? "🟢 Active" : "🔴 Inactive"}</span>
                    </div>
                  </div>

                  {/* Actions Bottom Bar */}
                  <div className="flex items-center justify-between pt-2 border-t border-[var(--border-subtle)] gap-2">
                    <div className="flex items-center gap-3">
                      <button
                        onClick={() => setInspectChar(c)}
                        className="text-xs text-[var(--muted)] hover:text-[var(--foreground)] flex items-center gap-1 font-medium transition-colors"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>Prompt</span>
                      </button>
                      {!c.is_deleted && c.is_active && (
                        <Link
                          href={`/chat?characterId=${c.id}`}
                          className="text-xs text-indigo-500 hover:text-indigo-400 flex items-center gap-1 font-semibold transition-colors"
                          title={`Chat with ${c.name}`}
                        >
                          <MessageSquare className="w-3.5 h-3.5" />
                          <span>Chat</span>
                        </Link>
                      )}
                    </div>

                    <div className="flex items-center gap-1.5">
                      {/* Featured toggle (for public characters) */}
                      {c.is_public && !c.is_deleted && (
                        <button
                          onClick={() => handleToggleFeatured(c)}
                          title={c.is_featured ? "Remove from featured" : "Set as featured guest waifu"}
                          className={`p-1.5 rounded-lg border transition-all ${
                            c.is_featured
                              ? "bg-amber-500/15 text-amber-500 border-amber-500/30"
                              : "text-[var(--muted-soft)] border-[var(--border)] hover:text-amber-500"
                          }`}
                        >
                          <Star className="w-3.5 h-3.5" />
                        </button>
                      )}

                      {/* Edit */}
                      <button
                        onClick={() => populateFormForEdit(c)}
                        title="Edit character"
                        className="p-1.5 rounded-lg border border-[var(--border)] text-[var(--muted-soft)] hover:text-[var(--foreground)] hover:border-[var(--border-hover)] transition-all"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>

                      {/* Delete */}
                      {!c.is_deleted && (
                        <button
                          onClick={() => openDeleteDialog(c)}
                          disabled={deletingId === c.id}
                          title="Archive character"
                          className="p-1.5 rounded-lg border border-[var(--border)] text-[var(--muted-soft)] hover:text-rose-500 hover:border-rose-500/30 transition-all"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ─── VIEW 2: MODERATION REVIEW QUEUE ───────────────────────────────── */}
      {activeView === "pending" && (
        <div className="space-y-4">
          <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-600 dark:text-amber-400 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-amber-500 shrink-0" />
              <span>
                <strong>Moderation Review Queue:</strong> Characters submitted by users for public publishing.
              </span>
            </div>
            <span className="font-mono font-bold">{pendingCharacters.length} Submissions</span>
          </div>

          {pendingCharacters.length === 0 ? (
            <EmptyState
              icon={<CheckCircle className="w-5 h-5 text-emerald-500" />}
              title="Queue is Clean"
              description="All user-submitted public characters have been reviewed! New submissions will automatically appear here."
            />
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {pendingCharacters.map((c) => (
                <div
                  key={c.id}
                  className="p-5 rounded-xl bg-[var(--surface-elevated)] border border-amber-500/30 shadow-xs space-y-4"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[var(--border)] pb-3">
                    <div className="flex items-center gap-3">
                      <AvatarDisplay url={c.avatar_url} name={c.name} size="lg" />
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-bold text-[var(--foreground)]">{c.name}</h3>
                          <Badge variant="warning">PENDING REVIEW</Badge>
                          <Badge variant="default">{c.category}</Badge>
                        </div>
                        <p className="text-xs text-indigo-500 font-medium">{c.title || "User Companion"}</p>
                        <p className="text-[11px] text-[var(--muted)] mt-0.5">
                          Submitted by: <strong className="text-[var(--foreground)]">{c.creator_email || "User"}</strong> • {new Date(c.created_at).toLocaleString()}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <Button
                        variant="success"
                        size="sm"
                        loading={moderatingId === c.id}
                        icon={<CheckCircle className="w-3.5 h-3.5" />}
                        onClick={() => handleApproveCharacter(c)}
                      >
                        Approve & Publish
                      </Button>
                      <Button
                        variant="destructive"
                        size="sm"
                        icon={<XCircle className="w-3.5 h-3.5" />}
                        onClick={() => setRejectingChar(c)}
                      >
                        Reject with Notice
                      </Button>
                    </div>
                  </div>

                  {c.tagline && (
                    <div className="p-2.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)]">
                      <strong className="text-[var(--muted)] font-medium">Tagline:</strong> &ldquo;{c.tagline}&rdquo;
                    </div>
                  )}

                  <div className="space-y-1">
                    <span className="text-[10px] font-bold text-[var(--muted)] uppercase tracking-wider">
                      Persona System Prompt
                    </span>
                    <pre className="p-3.5 rounded-lg bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] whitespace-pre-wrap font-mono max-h-48 overflow-y-auto leading-relaxed">
                      {c.system_prompt}
                    </pre>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ─── VIEW 3: POPULARITY ANALYTICS LEADERBOARD ──────────────────────── */}
      {activeView === "popularity" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-elevated)] overflow-hidden shadow-xs">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--table-header-bg)] text-[var(--muted)] font-semibold border-b border-[var(--border)] uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Rank</th>
                    <th className="py-3 px-4">Waifu Character</th>
                    <th className="py-3 px-4">Visibility</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4 text-right">Messages Sent</th>
                    <th className="py-3 px-4 text-right">Conversations</th>
                    <th className="py-3 px-4 text-right">Favorites</th>
                    <th className="py-3 px-4 text-right">Time Spent</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {popularCharacters.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8 text-[var(--muted)]">
                        No character usage metrics recorded yet.
                      </td>
                    </tr>
                  ) : (
                    popularCharacters.map((c, idx) => (
                      <tr key={c.id} className="hover:bg-[var(--table-row-hover)] transition-colors">
                        <td className="py-3 px-4 font-mono font-bold text-sm">
                          {idx === 0 ? "🥇 #1" : idx === 1 ? "🥈 #2" : idx === 2 ? "🥉 #3" : `#${idx + 1}`}
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2.5">
                            <AvatarDisplay url={c.avatar_url} name={c.name} size="sm" />
                            <div>
                              <p className="font-bold text-[var(--foreground)] truncate max-w-xs">{c.name}</p>
                              <p className="text-[10px] text-[var(--muted-soft)]">{c.creator_email || "System Default"}</p>
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          {c.is_deleted ? (
                            <Badge variant="destructive">Archived</Badge>
                          ) : c.is_public ? (
                            <Badge variant="success">Public</Badge>
                          ) : (
                            <Badge variant="muted">Private</Badge>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant="default">{c.category}</Badge>
                        </td>
                        <td className="py-3 px-4 text-right font-mono font-bold text-indigo-600 dark:text-indigo-400">
                          {c.total_messages.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-[var(--foreground)]">
                          {c.total_conversations.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-rose-500">
                          ♥ {c.total_favorites}
                        </td>
                        <td className="py-3 px-4 text-right font-mono font-semibold text-[var(--foreground)]">
                          {formatTimeSpent(c.total_time_spent_seconds)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ─── REJECTION MODAL ────────────────────────────────────────────────── */}
      {rejectingChar && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--surface-elevated)] border border-rose-500/40 rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl animate-in">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2 text-rose-500">
                <XCircle className="w-5 h-5" />
                <h3 className="text-base font-bold text-[var(--foreground)]">Reject Character Submission</h3>
              </div>
              <button onClick={() => setRejectingChar(null)} className="p-1 text-[var(--muted-soft)] hover:text-[var(--foreground)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-[var(--muted)]">
              Rejecting <strong>&ldquo;{rejectingChar.name}&rdquo;</strong> created by <strong>{rejectingChar.creator_email}</strong>.
            </p>

            <div className="space-y-2 text-xs">
              <label className="admin-label">Select Rejection Reason Preset</label>
              <div className="space-y-1.5">
                {REJECTION_TEMPLATES.map((tmpl) => (
                  <button
                    key={tmpl}
                    type="button"
                    onClick={() => {
                      setSelectedReasonTemplate(tmpl);
                      setCustomReasonText(tmpl);
                    }}
                    className={`w-full text-left p-2.5 rounded-lg border text-xs transition-all flex items-start justify-between gap-2 ${
                      selectedReasonTemplate === tmpl
                        ? "bg-rose-500/10 border-rose-500/50 text-rose-600 dark:text-rose-400"
                        : "bg-[var(--surface-input)] border-[var(--border)] text-[var(--foreground)]"
                    }`}
                  >
                    <span>{tmpl}</span>
                    {selectedReasonTemplate === tmpl && <Check className="w-3.5 h-3.5 text-rose-500 shrink-0" />}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5 text-xs">
              <label className="admin-label">Custom Rejection Notice</label>
              <textarea
                value={customReasonText}
                onChange={(e) => setCustomReasonText(e.target.value)}
                rows={3}
                placeholder="Explain why this submission was rejected..."
                className="w-full p-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none focus:border-rose-500 resize-none"
              />
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[var(--border)]">
              <Button variant="ghost" onClick={() => setRejectingChar(null)}>
                Cancel
              </Button>
              <Button
                variant="destructive"
                loading={moderatingId === rejectingChar.id}
                onClick={handleExecuteReject}
              >
                Confirm Rejection & Send Notice
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ─── SYSTEM PROMPT INSPECTOR MODAL ──────────────────────────────────── */}
      {inspectChar && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--surface-elevated)] border border-[var(--border)] rounded-2xl max-w-2xl w-full p-6 space-y-4 shadow-2xl animate-in">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2.5">
                <AvatarDisplay url={inspectChar.avatar_url} name={inspectChar.name} size="sm" />
                <div>
                  <h3 className="text-sm font-bold text-[var(--foreground)]">{inspectChar.name}</h3>
                  <p className="text-xs text-[var(--muted)]">{inspectChar.title}</p>
                </div>
              </div>
              <button onClick={() => setInspectChar(null)} className="p-1 text-[var(--muted-soft)] hover:text-[var(--foreground)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2">
              <span className="text-xs font-semibold text-[var(--foreground)]">Full Persona & System Prompt</span>
              <pre className="p-4 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-xs text-[var(--foreground)] whitespace-pre-wrap font-mono max-h-96 overflow-y-auto leading-relaxed">
                {inspectChar.system_prompt}
              </pre>
            </div>

            <div className="flex justify-end gap-2 pt-2 border-t border-[var(--border)]">
              {!inspectChar.is_deleted && inspectChar.is_active && (
                <Link
                  href={`/chat?characterId=${inspectChar.id}`}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-colors"
                >
                  <MessageSquare className="w-3.5 h-3.5" />
                  Chat with {inspectChar.name}
                </Link>
              )}
              <Button variant="outline" size="sm" onClick={() => setInspectChar(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* ─── CREATE & EDIT CHARACTER MODAL FORM ────────────────────────────── */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[var(--surface-elevated)] border border-[var(--border)] rounded-2xl max-w-2xl w-full p-6 space-y-4 shadow-2xl max-h-[90vh] overflow-y-auto animate-in">
            <div className="flex items-center justify-between border-b border-[var(--border)] pb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-500" />
                <h3 className="text-base font-bold text-[var(--foreground)]">
                  {editingChar ? `Edit ${editingChar.name}` : "Create New Waifu Character"}
                </h3>
              </div>
              <button onClick={() => setShowModal(false)} className="p-1 text-[var(--muted-soft)] hover:text-[var(--foreground)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmitCharacter} className="space-y-4 text-xs">
              {/* Row 1: Name & Category */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Character Name</label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    placeholder="e.g. Lashara"
                    className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500"
                  />
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-semibold text-[var(--foreground)]">Category</label>
                    <button
                      type="button"
                      onClick={() => setIsAddingNewCategory(!isAddingNewCategory)}
                      className="text-[10px] text-indigo-500 hover:underline"
                    >
                      {isAddingNewCategory ? "Select Existing" : "+ Create Category"}
                    </button>
                  </div>

                  {isAddingNewCategory ? (
                    <div className="flex items-center gap-1.5">
                      <input
                        type="text"
                        value={newCategoryInput}
                        onChange={(e) => setNewCategoryInput(e.target.value)}
                        placeholder="New category name..."
                        className="flex-1 px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500 text-xs"
                      />
                      <Button type="button" variant="primary" size="sm" onClick={handleAddNewCategory}>
                        Add
                      </Button>
                    </div>
                  ) : (
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500 text-xs"
                    >
                      {customCategories.map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  )}
                </div>
              </div>

              {/* Row 2: Title & Relationship */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Title / Role</label>
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    required
                    placeholder="e.g. Childhood Friend Companion"
                    className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Relationship Status</label>
                  <input
                    type="text"
                    value={relationshipStatus}
                    onChange={(e) => setRelationshipStatus(e.target.value)}
                    placeholder="e.g. Childhood Friend / Loyal Partner"
                    className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              {/* Row 3: Tagline & Personality Tags */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Catchphrase / Tagline</label>
                <input
                  type="text"
                  value={tagline}
                  onChange={(e) => setTagline(e.target.value)}
                  placeholder="e.g. Your cheerful childhood friend who always supports your dreams."
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500"
                />
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Personality Tags (comma-separated)</label>
                <input
                  type="text"
                  value={personalityTagsInput}
                  onChange={(e) => setPersonalityTagsInput(e.target.value)}
                  placeholder="e.g. Cheerful, Kind, Supportive, Anime"
                  className="w-full px-3 py-2 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500"
                />
              </div>

              {/* Greeting */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">Greeting Message</label>
                  <span className="text-[10px] text-pink-500 font-medium">Supports ||| or newlines & {'{user_name}'}</span>
                </div>
                <textarea
                  value={greeting}
                  onChange={(e) => setGreeting(e.target.value)}
                  rows={2}
                  placeholder="Hey {user_name}! I'm so happy you're here today ✨"
                  className="w-full p-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] outline-none focus:border-indigo-500 resize-none text-xs"
                />
              </div>

              {/* System Prompt */}
              <div className="space-y-1.5">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Persona System Prompt Instructions</label>
                <textarea
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  required
                  rows={4}
                  placeholder="Detailed persona prompt defining behavior, tone, memory rules, and speaking style..."
                  className="w-full p-2.5 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] text-[var(--foreground)] font-mono outline-none focus:border-indigo-500 resize-none text-xs leading-relaxed"
                />
              </div>

              {/* Avatar Dropzone & Upload */}
              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2">
                <label className="block text-xs font-semibold text-[var(--foreground)]">Avatar Image / Animated GIF</label>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={avatarUrlInput}
                    onChange={(e) => setAvatarUrlInput(e.target.value)}
                    placeholder="https://... or upload below"
                    className="flex-1 px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  />
                  <Button type="button" variant="secondary" size="sm" onClick={applyAvatarUrl}>
                    Apply
                  </Button>
                  <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shrink-0 transition-all flex items-center gap-1.5">
                    <Upload className="w-3.5 h-3.5" />
                    <span>{uploadingAvatar ? "Uploading..." : "Upload File"}</span>
                    <input type="file" accept="image/*,.gif" onChange={handleAvatarFileUpload} className="hidden" disabled={uploadingAvatar} />
                  </label>
                </div>
                {avatarUrl && <MediaPreview url={avatarUrl} type="avatar" />}
              </div>

              {/* Banner Dropzone & Upload (Landscape Hero for Featured Characters) */}
              <div className="p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)] space-y-2">
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold text-[var(--foreground)]">
                    Banner Image (Landscape Hero Carousel)
                  </label>
                  <span className="text-[10px] text-indigo-500 font-medium">Used for Featured Carousel (16:9 or wide)</span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={bannerUrlInput}
                    onChange={(e) => setBannerUrlInput(e.target.value)}
                    placeholder="https://... or upload wide landscape banner"
                    className="flex-1 px-3 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  />
                  <Button type="button" variant="secondary" size="sm" onClick={applyBannerUrl}>
                    Apply
                  </Button>
                  <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shrink-0 transition-all flex items-center gap-1.5">
                    <Upload className="w-3.5 h-3.5" />
                    <span>{uploadingBanner ? "Uploading..." : "Upload Banner"}</span>
                    <input type="file" accept="image/*,.gif" onChange={handleBannerFileUpload} className="hidden" disabled={uploadingBanner} />
                  </label>
                </div>
                {bannerUrl && <MediaPreview url={bannerUrl} type="banner" />}
              </div>


              {/* Visibility & Access Toggles */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 rounded-xl bg-[var(--surface-input)] border border-[var(--border)]">
                <div>
                  <label className="block text-[11px] font-semibold text-[var(--foreground)] mb-1">Catalog Scope</label>
                  <select
                    value={isPublic ? "public" : "private"}
                    onChange={(e) => setIsPublic(e.target.value === "public")}
                    className="w-full px-2 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  >
                    <option value="public">Public Official</option>
                    <option value="private">Private User</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--foreground)] mb-1">Access Level</label>
                  <select
                    value={accessLevel}
                    onChange={(e) => setAccessLevel(e.target.value as any)}
                    className="w-full px-2 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  >
                    <option value="free">Free Access</option>
                    <option value="vip">VIP Required</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--foreground)] mb-1">Guest Trial</label>
                  <select
                    value={isFeatured ? "true" : "false"}
                    onChange={(e) => setIsFeatured(e.target.value === "true")}
                    className="w-full px-2 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  >
                    <option value="false">Standard</option>
                    <option value="true">Featured Trial</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[var(--foreground)] mb-1">Status</label>
                  <select
                    value={isActive ? "true" : "false"}
                    onChange={(e) => setIsActive(e.target.value === "true")}
                    className="w-full px-2 py-1.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border)] text-[var(--foreground)] text-xs outline-none"
                  >
                    <option value="true">Active</option>
                    <option value="false">Disabled</option>
                  </select>
                </div>
              </div>

              {/* Form Buttons */}
              <div className="flex justify-end gap-2 pt-3 border-t border-[var(--border)]">
                <Button type="button" variant="ghost" onClick={() => setShowModal(false)}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" loading={submitting}>
                  {submitting ? "Saving..." : editingChar ? "Update Character" : "Create Character"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Confirm Dialog */}
      <ConfirmDialog
        isOpen={dialog.isOpen}
        title={dialog.title}
        description={dialog.description}
        confirmText={dialog.confirmText}
        onConfirm={dialog.onConfirm}
        onClose={() => setDialog((prev) => ({ ...prev, isOpen: false }))}
      />

      {/* Toast Notification */}
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}
