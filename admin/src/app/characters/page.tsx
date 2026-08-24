"use client";

import { useEffect, useState } from "react";
import { api, Character, PopularCharacter } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/ui/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  Sparkles, Plus, Trash2, RefreshCw, Eye,
  Tag, X, Star, Bot, Pencil, Upload, Image as ImageIcon, Film, AlertTriangle,
  CheckCircle, XCircle, Clock, TrendingUp, MessageSquare, Heart, ShieldAlert, BarChart3, Users, Check
} from "lucide-react";

const DEFAULT_CATEGORIES = ["General", "Anime", "Childhood Friend", "Yandere", "Tsundere", "Sci-Fi", "Romance", "Gaming", "Fantasy", "Life Coach"];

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
    <div className="relative group rounded-lg overflow-hidden border border-indigo-500/40 bg-zinc-950 p-1">
      {type === "avatar" ? (
        <div className="flex items-center gap-3">
          <img
            src={url}
            alt="Avatar Preview"
            className="w-16 h-16 rounded-xl object-cover border border-zinc-700 shadow-md"
            onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
          />
          <div className="text-[10px] space-y-1 min-w-0 flex-1">
            <div className="flex items-center gap-1">
              <Badge variant={isGif ? "primary" : "default"}>
                {isGif ? "Animated GIF" : "Static Image"}
              </Badge>
            </div>
            <p className="text-zinc-400 font-mono truncate max-w-xs">{url}</p>
          </div>
        </div>
      ) : (
        <div className="space-y-1.5">
          <div className="relative h-24 w-full rounded-lg overflow-hidden border border-zinc-800">
            <img
              src={url}
              alt="Banner Preview"
              className="w-full h-full object-cover"
              onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
            />
            <div className="absolute top-2 left-2">
              <Badge variant={isGif ? "primary" : "default"}>
                {isGif ? "Animated Banner GIF" : "Header Banner Image"}
              </Badge>
            </div>
          </div>
          <p className="text-[10px] text-zinc-400 font-mono truncate px-1">{url}</p>
        </div>
      )}
    </div>
  );
}

function AvatarDisplay({ url, name, size = "md" }: { url?: string | null; name: string; size?: "sm" | "md" | "lg" | "xl" }) {
  const sizeClass =
    size === "sm" ? "w-9 h-9 text-xs" :
    size === "lg" ? "w-14 h-14 text-base" :
    size === "xl" ? "w-20 h-20 text-xl" : "w-11 h-11 text-xs";

  if (url && url.trim()) {
    return (
      <img
        src={url}
        alt={name}
        className={`${sizeClass} rounded-xl object-cover border border-zinc-700 shadow-sm`}
        onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
      />
    );
  }
  return (
    <div className={`${sizeClass} rounded-xl bg-gradient-to-br from-indigo-600 to-purple-600 flex items-center justify-center font-bold text-white border border-indigo-500/30 font-mono`}>
      {name ? name.substring(0, 2).toUpperCase() : "??"}
    </div>
  );
}

export default function CharactersPage() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [pendingCharacters, setPendingCharacters] = useState<Character[]>([]);
  const [popularCharacters, setPopularCharacters] = useState<PopularCharacter[]>([]);
  
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState<"catalog" | "pending" | "popularity">("catalog");
  const [filterType, setFilterType] = useState<"all" | "public" | "private">("all");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  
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
    isOpen: boolean; title: string; description: string;
    confirmText: string; onConfirm: () => void;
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
  const [submitting, setSubmitting] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [uploadingBanner, setUploadingBanner] = useState(false);

  const resetForm = () => {
    setName(""); setTitle(""); setTagline(""); setDescription(""); setSystemPrompt("");
    setGreeting(""); setCategory("General"); setRelationshipStatus(""); setPersonalityTagsInput("");
    setAvatarUrl(""); setAvatarUrlInput(""); setBannerUrl(""); setBannerUrlInput("");
    setIsAddingNewCategory(false); setNewCategoryInput("");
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

    if (char.category && !customCategories.includes(char.category)) {
      setCustomCategories((prev) => [...prev, char.category]);
    }

    setShowModal(true);
  };

  const fetchAllData = async () => {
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

      // Collect categories dynamically
      const existingCats = Array.from(
        new Set([
          ...DEFAULT_CATEGORIES,
          ...fetchedChars.map((c) => c.category).filter(Boolean),
        ])
      );
      setCustomCategories(existingCats);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAllData(); }, []);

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

  const applyAvatarUrl = () => { setAvatarUrl(avatarUrlInput.trim()); };
  const applyBannerUrl = () => { setBannerUrl(bannerUrlInput.trim()); };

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
      setToast({ msg: "Avatar image/GIF uploaded to CDN successfully!", type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Avatar upload failed.", type: "error" });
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
      setToast({ msg: "Banner image/GIF uploaded to CDN successfully!", type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Banner upload failed.", type: "error" });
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
        name, title, tagline, description,
        system_prompt: systemPrompt,
        greeting, category,
        relationship_status: relationshipStatus || null,
        personality_tags: tagsString || null,
        avatar_url: avatarUrl || null,
        banner_url: bannerUrl || null,
        is_public: true,
      };

      if (editingChar) {
        const res = await api.put(`/admin/characters/${editingChar.id}`, payload);
        setCharacters((prev) => prev.map((c) => (c.id === editingChar.id ? res.data : c)));
        setToast({ msg: `Character '${name}' updated successfully!`, type: "success" });
      } else {
        const res = await api.post("/characters", payload);
        setCharacters((prev) => [res.data, ...prev]);
        setToast({ msg: `Character '${res.data.name}' created!`, type: "success" });
      }

      setShowModal(false);
      resetForm();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to save character.", type: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleApproveCharacter = async (char: Character) => {
    setModeratingId(char.id);
    try {
      await api.put(`/admin/characters/${char.id}/moderate`, { status: "approved" });
      setToast({ msg: `Character "${char.name}" approved! User notified via email 🎉`, type: "success" });
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to approve character.", type: "error" });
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
      setToast({ msg: `Character "${rejectingChar.name}" rejected. Rejection reason email sent.`, type: "success" });
      setRejectingChar(null);
      setSelectedReasonTemplate("");
      setCustomReasonText("");
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to reject character.", type: "error" });
    } finally {
      setModeratingId(null);
    }
  };

  const openDeleteDialog = (char: Character) => {
    setDialog({
      isOpen: true,
      title: "Delete Character",
      description: `Are you sure you want to soft delete "${char.name}"? It will be archived and hidden from public view, but analytics stats will remain intact.`,
      confirmText: "Soft Delete",
      onConfirm: () => executeDeleteCharacter(char),
    });
  };

  const executeDeleteCharacter = async (char: Character) => {
    setDeletingId(char.id);
    try {
      await api.delete(`/admin/characters/${char.id}`);
      setCharacters((prev) => prev.map((c) => c.id === char.id ? { ...c, is_deleted: true, is_active: false } : c));
      setToast({ msg: `"${char.name}" soft deleted (analytics retained).`, type: "success" });
      fetchAllData();
    } catch {
      setToast({ msg: "Failed to delete character.", type: "error" });
    } finally {
      setDeletingId(null);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const handleToggleFeatured = async (character: Character) => {
    try {
      const nextState = !character.is_featured;
      await api.put(`/admin/characters/${character.id}`, { is_featured: nextState, is_active: true });
      setToast({
        msg: `${character.name} is ${nextState ? "now a featured waifu!" : "no longer featured."}`,
        type: "success",
      });
      fetchAllData();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to update featured status.", type: "error" });
    }
  };

  const featuredWaifus = characters.filter((c) => c.is_featured && !c.is_deleted);

  const filteredCharacters = characters.filter((c) => {
    if (filterType === "public" && !c.is_public) return false;
    if (filterType === "private" && c.is_public) return false;
    if (selectedCategory !== "All" && c.category !== selectedCategory) return false;
    return true;
  });

  return (
    <div className="space-y-6 w-full max-w-7xl mx-auto">

      <PageHeader
        title="Waifu Characters & Moderation"
        description="Approve community submissions, manage AI companions, inspect popularity analytics, and edit waifu profiles."
        eyebrow="Character Operations Hub"
        icon={<Sparkles className="w-5 h-5 text-indigo-400" />}
        actions={
          <>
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
              onClick={() => { resetForm(); setShowModal(true); }}
            >
              New Character
            </Button>
          </>
        }
      />

      {/* Overview Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div
          onClick={() => setActiveView("catalog")}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeView === "catalog"
              ? "bg-indigo-600/10 border-indigo-500/50 shadow-md"
              : "bg-[#121215] border-[#27272a] hover:border-zinc-700"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-medium">All Characters</span>
            <Bot className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-white">{characters.length}</span>
            <span className="text-[10px] text-zinc-500">
              {characters.filter((c) => c.is_public).length} Public / {characters.filter((c) => !c.is_public).length} Private
            </span>
          </div>
        </div>

        <div
          onClick={() => setActiveView("pending")}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeView === "pending"
              ? "bg-amber-500/15 border-amber-500/50 shadow-md"
              : pendingCharacters.length > 0
              ? "bg-amber-500/10 border-amber-500/30 hover:border-amber-500/50"
              : "bg-[#121215] border-[#27272a] hover:border-zinc-700"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-amber-400">Pending Review</span>
            <Clock className="w-4 h-4 text-amber-400 animate-pulse" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-amber-300">{pendingCharacters.length}</span>
            {pendingCharacters.length > 0 ? (
              <Badge variant="warning" dot>Action Required</Badge>
            ) : (
              <span className="text-[10px] text-zinc-500">Queue Clean</span>
            )}
          </div>
        </div>

        <div
          onClick={() => setActiveView("popularity")}
          className={`p-4 rounded-xl border transition-all cursor-pointer ${
            activeView === "popularity"
              ? "bg-purple-600/10 border-purple-500/50 shadow-md"
              : "bg-[#121215] border-[#27272a] hover:border-zinc-700"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-medium">Popularity Ranking</span>
            <TrendingUp className="w-4 h-4 text-purple-400" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-purple-300">{popularCharacters.length}</span>
            <span className="text-[10px] text-zinc-500">Usage Analytics</span>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-[#121215] border border-[#27272a]">
          <div className="flex items-center justify-between">
            <span className="text-xs text-zinc-400 font-medium">Featured Guest Waifus</span>
            <Star className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="text-2xl font-bold text-white">{featuredWaifus.length}</span>
            <Badge variant={featuredWaifus.length > 0 ? "success" : "destructive"}>
              {featuredWaifus.length > 0 ? "Trial Active" : "No Waifu Set"}
            </Badge>
          </div>
        </div>
      </div>

      {/* Main View Switcher Header */}
      <div className="flex items-center gap-2 border-b border-zinc-800 pb-3">
        <button
          onClick={() => setActiveView("catalog")}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
            activeView === "catalog"
              ? "bg-indigo-600 text-white shadow-md"
              : "bg-zinc-900 text-zinc-400 hover:text-white border border-zinc-800"
          }`}
        >
          <Bot className="w-3.5 h-3.5" /> Character Catalog ({characters.length})
        </button>

        <button
          onClick={() => setActiveView("pending")}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all relative ${
            activeView === "pending"
              ? "bg-amber-500 text-black shadow-md"
              : "bg-zinc-900 text-amber-400 hover:text-amber-300 border border-amber-500/30"
          }`}
        >
          <Clock className="w-3.5 h-3.5" /> Pending Approvals ({pendingCharacters.length})
          {pendingCharacters.length > 0 && (
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-ping absolute -top-1 -right-1" />
          )}
        </button>

        <button
          onClick={() => setActiveView("popularity")}
          className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
            activeView === "popularity"
              ? "bg-purple-600 text-white shadow-md"
              : "bg-zinc-900 text-purple-300 hover:text-white border border-zinc-800"
          }`}
        >
          <BarChart3 className="w-3.5 h-3.5" /> Popularity Analytics
        </button>
      </div>

      {/* ======================= VIEW 1: PENDING APPROVAL QUEUE ======================= */}
      {activeView === "pending" && (
        <div className="space-y-4">
          {pendingCharacters.length === 0 ? (
            <EmptyState
              icon={<CheckCircle className="w-6 h-6 text-green-400" />}
              title="No Pending Submissions"
              description="All user-submitted public characters have been reviewed! Submissions will automatically appear here when published by users."
            />
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {pendingCharacters.map((c) => (
                <div
                  key={c.id}
                  className="p-5 rounded-xl bg-[#121215] border border-amber-500/40 shadow-lg space-y-4"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-800/80 pb-3">
                    <div className="flex items-center gap-3">
                      <AvatarDisplay url={c.avatar_url} name={c.name} size="lg" />
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-bold text-white">{c.name}</h3>
                          <Badge variant="warning">PENDING REVIEW ⏳</Badge>
                          <Badge variant="default">{c.category}</Badge>
                        </div>
                        <p className="text-xs text-indigo-300 font-medium">{c.title || "User Companion"}</p>
                        <p className="text-[11px] text-zinc-400 mt-0.5">
                          Submitted by: <strong className="text-zinc-200">{c.creator_email || "User"}</strong> • {new Date(c.created_at).toLocaleString()}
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
                        Approve & Publish 🚀
                      </Button>
                      <Button
                        variant="destructive"
                        size="sm"
                        icon={<XCircle className="w-3.5 h-3.5" />}
                        onClick={() => setRejectingChar(c)}
                      >
                        Reject with Reason
                      </Button>
                    </div>
                  </div>

                  {c.tagline && (
                    <div className="p-2.5 rounded-lg bg-zinc-900/80 border border-zinc-800 text-xs text-zinc-300">
                      <strong className="text-zinc-400 font-medium">Tagline:</strong> &ldquo;{c.tagline}&rdquo;
                    </div>
                  )}

                  {c.greeting && (
                    <div className="p-2.5 rounded-lg bg-zinc-900/80 border border-zinc-800 text-xs text-zinc-300">
                      <strong className="text-zinc-400 font-medium">Greeting Message:</strong> &ldquo;{c.greeting}&rdquo;
                    </div>
                  )}

                  <div className="space-y-1">
                    <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">System Prompt (Persona Instructions)</span>
                    <pre className="p-3.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-300 whitespace-pre-wrap font-mono max-h-48 overflow-y-auto leading-relaxed">
                      {c.system_prompt}
                    </pre>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ======================= VIEW 2: POPULARITY ANALYTICS ======================= */}
      {activeView === "popularity" && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-purple-600/10 border border-purple-500/20 text-purple-200 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-purple-400 shrink-0" />
              <span>
                <strong>Popularity Analytics Engine:</strong> Ranks characters based on user conversation volume, message activity, user favorites, and time spent.
              </span>
            </div>
            <Badge variant="primary">Soft-Deleted Data Preserved 📊</Badge>
          </div>

          <div className="rounded-xl border border-[#27272a] bg-[#121215] overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-zinc-300">
                <thead className="bg-zinc-900/90 text-zinc-400 font-semibold border-b border-zinc-800 uppercase text-[10px] tracking-wider">
                  <tr>
                    <th className="py-3 px-4">Rank</th>
                    <th className="py-3 px-4">Waifu Character</th>
                    <th className="py-3 px-4">Category</th>
                    <th className="py-3 px-4">Status & Approval</th>
                    <th className="py-3 px-4 text-right">Messages Sent</th>
                    <th className="py-3 px-4 text-right">Conversations</th>
                    <th className="py-3 px-4 text-right">Favorites</th>
                    <th className="py-3 px-4 text-right">Time Spent</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60">
                  {popularCharacters.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="text-center py-8 text-zinc-500">
                        No character usage stats recorded yet.
                      </td>
                    </tr>
                  ) : (
                    popularCharacters.map((c, idx) => (
                      <tr
                        key={c.id}
                        className={`hover:bg-zinc-900/50 transition-colors ${
                          c.is_deleted ? "opacity-60 bg-red-950/10" : ""
                        }`}
                      >
                        <td className="py-3 px-4 font-mono font-bold text-sm">
                          {idx === 0 ? "🥇 #1" : idx === 1 ? "🥈 #2" : idx === 2 ? "🥉 #3" : `#${idx + 1}`}
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2.5">
                            <AvatarDisplay url={c.avatar_url} name={c.name} size="sm" />
                            <div>
                              <p className="font-bold text-white truncate max-w-xs">{c.name}</p>
                              <p className="text-[10px] text-zinc-400">{c.creator_email || "System Default"}</p>
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant="default">{c.category}</Badge>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            {c.is_deleted ? (
                              <Badge variant="destructive">Archived 🗑️</Badge>
                            ) : c.approval_status === "pending" ? (
                              <Badge variant="warning">Pending ⏳</Badge>
                            ) : c.approval_status === "rejected" ? (
                              <Badge variant="destructive">Rejected ❌</Badge>
                            ) : (
                              <Badge variant="success">Approved 🌐</Badge>
                            )}
                            <span className="text-[10px] text-zinc-400">
                              {c.is_public ? "Public" : "Private"}
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-4 text-right font-mono font-bold text-purple-300 text-sm">
                          {c.total_messages.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-zinc-300">
                          {c.total_conversations.toLocaleString()}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-pink-400">
                          ♥ {c.total_favorites}
                        </td>
                        <td className="py-3 px-4 text-right font-mono text-indigo-300 font-semibold">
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

      {/* ======================= VIEW 3: MAIN CATALOG GRID ======================= */}
      {activeView === "catalog" && (
        <div className="space-y-6">
          {/* Featured Waifus Hero Banner */}
          {featuredWaifus.length > 0 ? (
            <div className="p-5 rounded-xl bg-[#121215] border border-indigo-500/30 space-y-4 shadow-sm">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2 border-b border-zinc-800/60">
                <div className="flex items-center gap-2">
                  <Badge variant="primary">Featured Guest Waifus ({featuredWaifus.length})</Badge>
                  <Badge variant="success" dot>Guest Trial Active</Badge>
                </div>
                <p className="text-xs text-zinc-400">
                  Guest users can chat with any featured waifu during trial sessions.
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {featuredWaifus.map((waifu) => (
                  <div key={waifu.id} className="p-3 rounded-lg bg-zinc-900/80 border border-zinc-800 flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <AvatarDisplay url={waifu.avatar_url} name={waifu.name} size="sm" />
                      <div className="min-w-0">
                        <p className="text-xs font-bold text-white truncate">{waifu.name}</p>
                        <p className="text-[10px] text-indigo-300 truncate">{waifu.title || "AI Companion"}</p>
                      </div>
                    </div>
                    <button
                      onClick={() => populateFormForEdit(waifu)}
                      className="p-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 hover:text-white transition-all shrink-0"
                      title="Edit Waifu"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-300 flex items-center gap-3 text-xs">
              <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
              <div className="flex-1">
                <p className="font-semibold">No Featured Guest Waifus Selected</p>
                <p className="text-zinc-400 text-xs mt-0.5">
                  Guest users cannot start a free trial chat until at least one character is selected. Click <strong className="text-amber-300">Set Featured</strong> on any character below to activate guest trial mode.
                </p>
              </div>
            </div>
          )}

          {/* Filters Bar & Category Pills */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-1.5 bg-zinc-900 border border-zinc-800 rounded-lg p-1">
              {(["all", "public", "private"] as const).map((f) => {
                const labels = { all: `All (${characters.length})`, public: `Public (${characters.filter(c => c.is_public).length})`, private: `Private (${characters.filter(c => !c.is_public).length})` };
                const active = filterType === f;
                return (
                  <button
                    key={f}
                    onClick={() => setFilterType(f)}
                    className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${active ? "bg-zinc-800 text-white shadow-sm" : "text-zinc-400 hover:text-white"}`}
                  >
                    {labels[f]}
                  </button>
                );
              })}
            </div>

            <div className="flex items-center gap-1.5 overflow-x-auto py-1">
              {["All", ...customCategories].map((cat) => (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                    selectedCategory === cat
                      ? "bg-indigo-600 text-white shadow-sm"
                      : "bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-white"
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          {/* Character Grid */}
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-48 rounded-xl bg-zinc-900 border border-zinc-800 animate-pulse" />
              ))}
            </div>
          ) : filteredCharacters.length === 0 ? (
            <EmptyState
              icon={<Bot className="w-5 h-5" />}
              title="No Characters Found"
              description="No characters match your current filter. Try changing the category or visibility filter."
              action={
                <Button
                  variant="primary"
                  size="sm"
                  icon={<Plus className="w-3.5 h-3.5" />}
                  onClick={() => { resetForm(); setShowModal(true); }}
                >
                  Create Character
                </Button>
              }
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredCharacters.map((c) => (
                <div
                  key={c.id}
                  className={`p-4 rounded-xl bg-[#121215] border flex flex-col justify-between gap-3 transition-all ${
                    c.is_deleted
                      ? "border-red-900/50 opacity-65 bg-red-950/10"
                      : c.is_featured
                      ? "border-indigo-500/40 shadow-sm"
                      : "border-[#27272a] hover:border-zinc-700"
                  }`}
                >
                  <div className="space-y-2.5">
                    <div className="flex items-start gap-3">
                      <AvatarDisplay url={c.avatar_url} name={c.name} size="lg" />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-1.5 flex-wrap">
                          <h3 className="text-sm font-bold text-white truncate">{c.name}</h3>
                          {c.is_deleted ? (
                            <Badge variant="destructive">Archived 🗑️</Badge>
                          ) : c.approval_status === "pending" ? (
                            <Badge variant="warning">Pending ⏳</Badge>
                          ) : c.approval_status === "rejected" ? (
                            <Badge variant="destructive">Rejected ❌</Badge>
                          ) : (
                            <Badge variant="success">Approved 🌐</Badge>
                          )}
                          {c.is_featured && <Badge variant="primary">Featured</Badge>}
                        </div>
                        <p className="text-xs text-indigo-300 font-medium truncate">{c.title || "AI Companion"}</p>
                        
                        <div className="flex items-center gap-1 mt-1.5">
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-zinc-900 text-zinc-400 border border-zinc-800">
                            <Tag className="w-2.5 h-2.5 text-zinc-400" /> {c.category || "General"}
                          </span>
                        </div>
                      </div>
                    </div>

                    {c.description && (
                      <p className="text-xs text-zinc-400 line-clamp-2 leading-relaxed">{c.description}</p>
                    )}

                    {c.rejection_reason && (
                      <div className="p-2 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-[11px]">
                        <strong>Rejection Reason:</strong> {c.rejection_reason}
                      </div>
                    )}

                    <button
                      onClick={() => setInspectChar(c)}
                      className="w-full text-left p-2.5 rounded-lg bg-zinc-900/60 border border-zinc-800 hover:border-zinc-700 transition-all group"
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-[10px] font-semibold text-zinc-500 uppercase">System Prompt</span>
                        <Eye className="w-3 h-3 text-zinc-500 group-hover:text-indigo-400 transition-colors" />
                      </div>
                      <p className="text-xs text-zinc-400 line-clamp-2 font-mono">{c.system_prompt}</p>
                    </button>
                  </div>

                  <div className="flex items-center justify-between pt-2 border-t border-zinc-800/80">
                    <span className="text-[10px] text-zinc-500 truncate max-w-[120px]">{c.creator_email || "System"}</span>
                    <div className="flex items-center gap-1.5">
                      {!c.is_deleted && (
                        <button
                          onClick={() => handleToggleFeatured(c)}
                          className={`px-2.5 py-1 rounded-lg text-xs font-medium border transition-all ${
                            c.is_featured
                              ? "bg-indigo-500/10 text-indigo-400 border-indigo-500/30 hover:bg-red-500/10 hover:text-red-400 hover:border-red-500/30"
                              : "bg-zinc-900 hover:bg-indigo-500/10 text-zinc-300 hover:text-indigo-400 border-zinc-800 hover:border-indigo-500/20"
                          }`}
                        >
                          {c.is_featured ? "★ Featured" : "☆ Set Featured"}
                        </button>
                      )}
                      <button
                        onClick={() => populateFormForEdit(c)}
                        className="p-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-white border border-zinc-800 transition-all"
                        title="Edit"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      {!c.is_deleted && (
                        <button
                          onClick={() => openDeleteDialog(c)}
                          disabled={deletingId === c.id}
                          className="p-1.5 rounded-lg bg-zinc-900 hover:bg-rose-500/10 text-zinc-500 hover:text-rose-400 border border-zinc-800 transition-all disabled:opacity-40"
                          title="Soft Delete"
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

      {/* ======================= REJECTION MODAL ======================= */}
      {rejectingChar && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121215] border border-red-500/40 rounded-xl max-w-lg w-full p-5 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <div className="flex items-center gap-2 text-red-400">
                <XCircle className="w-5 h-5" />
                <h3 className="text-base font-bold text-white">Reject Character Submission</h3>
              </div>
              <button onClick={() => setRejectingChar(null)} className="p-1 text-zinc-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-zinc-400">
              Rejecting <strong>"{rejectingChar.name}"</strong> created by <strong>{rejectingChar.creator_email}</strong>. An email notification containing the rejection reason will be automatically sent to the creator.
            </p>

            <div className="space-y-2 text-xs">
              <label className="admin-label">Select Pre-configured Rejection Reason Template</label>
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
                        ? "bg-red-500/10 border-red-500/50 text-red-300"
                        : "bg-zinc-900 border-zinc-800 text-zinc-300 hover:bg-zinc-800"
                    }`}
                  >
                    <span>{tmpl}</span>
                    {selectedReasonTemplate === tmpl && <Check className="w-3.5 h-3.5 text-red-400 shrink-0" />}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5 text-xs">
              <label className="admin-label">Or Type Custom Rejection Note</label>
              <textarea
                value={customReasonText}
                onChange={(e) => setCustomReasonText(e.target.value)}
                rows={3}
                placeholder="Explain why this character submission is rejected..."
                className="admin-input resize-none"
              />
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-zinc-800">
              <Button variant="ghost" onClick={() => setRejectingChar(null)}>
                Cancel
              </Button>
              <Button
                variant="destructive"
                loading={moderatingId === rejectingChar.id}
                onClick={handleExecuteReject}
              >
                Confirm Rejection & Send Email
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* System Prompt Inspector Modal */}
      {inspectChar && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121215] border border-[#27272a] rounded-xl max-w-2xl w-full p-5 space-y-4 shadow-xl">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <div className="flex items-center gap-2">
                <AvatarDisplay url={inspectChar.avatar_url} name={inspectChar.name} size="sm" />
                <div>
                  <h3 className="text-sm font-bold text-white">{inspectChar.name}</h3>
                  <p className="text-xs text-zinc-400">{inspectChar.title}</p>
                </div>
              </div>
              <button onClick={() => setInspectChar(null)} className="p-1 text-zinc-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-2">
              <span className="text-xs font-semibold text-zinc-400">Full System Prompt</span>
              <pre className="p-3.5 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-300 whitespace-pre-wrap font-mono max-h-96 overflow-y-auto leading-relaxed">
                {inspectChar.system_prompt}
              </pre>
            </div>
            <div className="flex justify-end">
              <button onClick={() => setInspectChar(null)} className="px-4 py-1.5 rounded-lg bg-zinc-900 border border-zinc-800 text-white text-xs font-medium">
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create / Edit Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121215] border border-[#27272a] rounded-xl max-w-2xl w-full p-5 space-y-4 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <h3 className="text-sm font-bold text-white">
                {editingChar ? `Edit ${editingChar.name}` : "Create New Waifu Character"}
              </h3>
              <button onClick={() => setShowModal(false)} className="p-1 text-zinc-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmitCharacter} className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="admin-label">Character Name</label>
                  <input type="text" value={name} onChange={(e) => setName(e.target.value)}
                    required placeholder="e.g. Lashara" className="admin-input" />
                </div>
                
                {/* Category Selection & Custom Category Creator */}
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="admin-label mb-0">Category</label>
                    <button
                      type="button"
                      onClick={() => setIsAddingNewCategory(!isAddingNewCategory)}
                      className="text-[10px] text-indigo-400 hover:underline flex items-center gap-0.5"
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
                        placeholder="e.g. Yandere / Sci-Fi"
                        className="admin-input flex-1"
                      />
                      <Button type="button" variant="primary" size="sm" onClick={handleAddNewCategory}>
                        Add
                      </Button>
                    </div>
                  ) : (
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="admin-input"
                    >
                      {customCategories.map((c) => (
                        <option key={c} value={c}>{c}</option>
                      ))}
                    </select>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="admin-label">Title / Role</label>
                  <input type="text" value={title} onChange={(e) => setTitle(e.target.value)}
                    required placeholder="e.g. Childhood Friend Companion" className="admin-input" />
                </div>
                <div>
                  <label className="admin-label">Relationship Status</label>
                  <input type="text" value={relationshipStatus} onChange={(e) => setRelationshipStatus(e.target.value)}
                    placeholder="e.g. Childhood Friend / Spirit Guardian" className="admin-input" />
                </div>
              </div>

              <div>
                <label className="admin-label">Tagline (Catchphrase)</label>
                <input type="text" value={tagline} onChange={(e) => setTagline(e.target.value)}
                  placeholder="e.g. Your cheerful childhood friend who secretly has a crush on you." className="admin-input" />
              </div>

              <div>
                <label className="admin-label">Personality Tags (comma-separated)</label>
                <input type="text" value={personalityTagsInput} onChange={(e) => setPersonalityTagsInput(e.target.value)}
                  placeholder="e.g. Childhood Friend, Cheerful, Cute" className="admin-input" />
              </div>

              <div>
                <label className="admin-label">Short Description</label>
                <input type="text" value={description} onChange={(e) => setDescription(e.target.value)}
                  placeholder="Brief summary of character persona" className="admin-input" />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1">
                  <label className="admin-label mb-0">Greeting Messages</label>
                  <span className="text-[10px] text-pink-400 font-medium">Supports ||| or newlines & {'{user_name}'}</span>
                </div>
                <textarea value={greeting} onChange={(e) => setGreeting(e.target.value)}
                  rows={3} placeholder="Option 1 (Use |||):&#10;Hey {user_name}! I was waiting for you 💕 ||| Hi {user_name}! Happy to talk with you today ✨&#10;&#10;Option 2 (Newlines):&#10;Hey {user_name}! I was waiting for you 💕&#10;Hi {user_name}! Happy to talk with you today ✨"
                  className="admin-input resize-none" />
                <p className="text-[11px] text-zinc-400 mt-1">
                  Tip: Separate multiple greetings using <code className="text-pink-300 font-mono">|||</code> or separate lines. Use <code className="text-pink-300 font-mono">{'{user_name}'}</code> to address the user by name!
                </p>
              </div>

              <div>
                <label className="admin-label">System Prompt (AI Instructions)</label>
                <textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)}
                  required rows={4}
                  placeholder="Detailed instructions defining tone, behavior, and personality..."
                  className="admin-input font-mono resize-none" />
              </div>

              {/* Avatar File Upload & URL Dropzone */}
              <div className="space-y-2 p-3.5 rounded-xl bg-zinc-900/80 border border-zinc-800">
                <div className="flex items-center justify-between">
                  <label className="admin-label mb-0 flex items-center gap-1.5">
                    <ImageIcon className="w-3.5 h-3.5 text-indigo-400" />
                    Avatar Image / Animated GIF
                  </label>
                  <span className="text-[10px] text-zinc-500">Supports PNG, JPG, WEBP, GIF (up to 10MB)</span>
                </div>

                <div className="flex items-center gap-2">
                  <input type="text" value={avatarUrlInput} onChange={(e) => setAvatarUrlInput(e.target.value)}
                    placeholder="https://... or click upload" className="admin-input flex-1" />
                  <Button type="button" variant="secondary" size="sm" onClick={applyAvatarUrl}>
                    Apply URL
                  </Button>
                  <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shrink-0 transition-all flex items-center gap-1.5 shadow-sm">
                    <Upload className="w-3.5 h-3.5" />
                    {uploadingAvatar ? "Uploading..." : "Upload File / GIF"}
                    <input type="file" accept="image/*,.gif" onChange={handleAvatarFileUpload} className="hidden" disabled={uploadingAvatar} />
                  </label>
                </div>

                {avatarUrl && <MediaPreview url={avatarUrl} type="avatar" />}
              </div>

              {/* Banner File Upload & URL Dropzone */}
              <div className="space-y-2 p-3.5 rounded-xl bg-zinc-900/80 border border-zinc-800">
                <div className="flex items-center justify-between">
                  <label className="admin-label mb-0 flex items-center gap-1.5">
                    <Film className="w-3.5 h-3.5 text-purple-400" />
                    Header Banner Image / Animated GIF
                  </label>
                  <span className="text-[10px] text-zinc-500">Supports Header Banners & Animated GIFs</span>
                </div>

                <div className="flex items-center gap-2">
                  <input type="text" value={bannerUrlInput} onChange={(e) => setBannerUrlInput(e.target.value)}
                    placeholder="https://... or click upload" className="admin-input flex-1" />
                  <Button type="button" variant="secondary" size="sm" onClick={applyBannerUrl}>
                    Apply URL
                  </Button>
                  <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold shrink-0 transition-all flex items-center gap-1.5 shadow-sm">
                    <Upload className="w-3.5 h-3.5" />
                    {uploadingBanner ? "Uploading..." : "Upload Banner / GIF"}
                    <input type="file" accept="image/*,.gif" onChange={handleBannerFileUpload} className="hidden" disabled={uploadingBanner} />
                  </label>
                </div>

                {bannerUrl && <MediaPreview url={bannerUrl} type="banner" />}
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-[var(--border)]">
                <Button type="button" variant="ghost" onClick={() => setShowModal(false)}>Cancel</Button>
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
