"use client";

import { useEffect, useState } from "react";
import { api, Character } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import {
  Sparkles, Plus, Trash2, Globe, Lock, RefreshCw, Eye,
  Tag, Image as ImageIcon, Check, X, Star,
  Bot, Pencil, Upload, ExternalLink, MessageSquare, AlertTriangle, ShieldCheck, Heart
} from "lucide-react";

const CATEGORIES = ["General", "Sci-Fi", "Philosophy", "Creative", "Anime", "Romance", "Life Coach"];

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
  const [loading, setLoading] = useState(true);
  const [filterType, setFilterType] = useState<"all" | "public" | "private">("all");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  
  // Modal states
  const [showModal, setShowModal] = useState(false);
  const [editingChar, setEditingChar] = useState<Character | null>(null);
  const [inspectChar, setInspectChar] = useState<Character | null>(null);
  
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  const [dialog, setDialog] = useState<{
    isOpen: boolean; title: string; description: string;
    confirmText: string; onConfirm: () => void;
  }>({ isOpen: false, title: "", description: "", confirmText: "", onConfirm: () => {} });

  // Form state
  const [name, setName] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [greeting, setGreeting] = useState("");
  const [category, setCategory] = useState("General");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [avatarUrlInput, setAvatarUrlInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);

  const resetForm = () => {
    setName(""); setTitle(""); setDescription(""); setSystemPrompt("");
    setGreeting(""); setCategory("General"); setAvatarUrl(""); setAvatarUrlInput("");
    setEditingChar(null);
  };

  const populateFormForEdit = (char: Character) => {
    setEditingChar(char);
    setName(char.name || "");
    setTitle(char.title || "");
    setDescription(char.description || "");
    setSystemPrompt(char.system_prompt || "");
    setGreeting(char.greeting || "");
    setCategory(char.category || "General");
    setAvatarUrl(char.avatar_url || "");
    setAvatarUrlInput(char.avatar_url || "");
    setShowModal(true);
  };

  const fetchCharacters = async () => {
    setLoading(true);
    try {
      const res = await api.get("/admin/characters");
      setCharacters(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchCharacters(); }, []);

  const applyAvatarUrl = () => {
    setAvatarUrl(avatarUrlInput.trim());
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingImage(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await api.post("/uploads/avatar", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const uploadedUrl = res.data.avatar_url;
      setAvatarUrl(uploadedUrl);
      setAvatarUrlInput(uploadedUrl);
      setToast({ msg: "Avatar uploaded successfully via CDN/Storage!", type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Upload failed. Verify CDN config in Remote Vault.", type: "error" });
    } finally {
      setUploadingImage(false);
    }
  };

  const handleSubmitCharacter = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload = {
        name, title, description,
        system_prompt: systemPrompt,
        greeting, category,
        avatar_url: avatarUrl || null,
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

  const openDeleteDialog = (char: Character) => {
    setDialog({
      isOpen: true,
      title: "Delete Character",
      description: `Are you sure you want to delete "${char.name}"? This removes the character from all active conversations.`,
      confirmText: "Delete",
      onConfirm: () => executeDeleteCharacter(char),
    });
  };

  const executeDeleteCharacter = async (char: Character) => {
    setDeletingId(char.id);
    try {
      await api.delete(`/admin/characters/${char.id}`);
      setCharacters((prev) => prev.filter((c) => (c.id !== char.id)));
      setToast({ msg: `"${char.name}" deleted.`, type: "success" });
    } catch {
      setToast({ msg: "Failed to delete character.", type: "error" });
    } finally {
      setDeletingId(null);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const handleSetFeatured = async (character: Character) => {
    try {
      await api.put(`/admin/characters/${character.id}`, { is_featured: true, is_active: true });
      setToast({ msg: `${character.name} is now the featured guest character!`, type: "success" });
      fetchCharacters();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to set featured character.", type: "error" });
    }
  };

  const activeFeaturedWaifu = characters.find((c) => c.is_featured);

  const filteredCharacters = characters.filter((c) => {
    if (filterType === "public" && !c.is_public) return false;
    if (filterType === "private" && c.is_public) return false;
    if (selectedCategory !== "All" && c.category !== selectedCategory) return false;
    return true;
  });

  return (
    <div className="space-y-6 w-full font-sans max-w-7xl mx-auto">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-800/80 pb-5">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-indigo-400" />
            <span>Waifu Character Directory</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Create, edit, and configure system waifus and select the **Active Featured Guest Waifu**.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={fetchCharacters}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 hover:border-zinc-700 text-zinc-200 text-xs font-medium transition-all"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-zinc-400 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button
            onClick={() => { resetForm(); setShowModal(true); }}
            className="flex items-center gap-2 px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-sm transition-all"
          >
            <Plus className="w-4 h-4" />
            New Character
          </button>
        </div>
      </div>

      {/* Active Featured Guest Waifu Hero Card */}
      {activeFeaturedWaifu ? (
        <div className="p-5 rounded-xl bg-[#121215] border border-indigo-500/30 space-y-4 shadow-sm">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-5">
            <div className="flex items-start gap-4">
              <div className="relative shrink-0">
                <AvatarDisplay url={activeFeaturedWaifu.avatar_url} name={activeFeaturedWaifu.name} size="xl" />
                <span className="absolute -top-1.5 -right-1.5 p-1 rounded-full bg-indigo-600 text-white border border-indigo-400">
                  <Star className="w-3.5 h-3.5 fill-white" />
                </span>
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 uppercase tracking-wider">
                    Featured Guest Waifu
                  </span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 uppercase">
                    Guest Trial Active
                  </span>
                </div>
                <h2 className="text-xl font-bold text-white tracking-tight">{activeFeaturedWaifu.name}</h2>
                <p className="text-xs text-indigo-300 font-medium">{activeFeaturedWaifu.title}</p>
                {activeFeaturedWaifu.greeting && (
                  <p className="text-xs text-zinc-300 italic pt-1">
                    &ldquo;{activeFeaturedWaifu.greeting}&rdquo;
                  </p>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                onClick={() => populateFormForEdit(activeFeaturedWaifu)}
                className="px-3 py-2 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-zinc-200 text-xs font-medium flex items-center gap-1.5 border border-zinc-800 transition-all"
              >
                <Pencil className="w-3.5 h-3.5 text-indigo-400" />
                Edit Character
              </button>
              <a
                href="/chat"
                className="px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold flex items-center gap-1.5 transition-all shadow-sm"
              >
                <MessageSquare className="w-3.5 h-3.5" />
                Test Sandbox
              </a>
            </div>
          </div>
        </div>
      ) : (
        <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-300 flex items-center gap-3 text-xs">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          <div className="flex-1">
            <p className="font-semibold">No Featured Guest Waifu Selected</p>
            <p className="text-zinc-400 text-xs mt-0.5">
              Guest users cannot start a free trial chat until a character is selected. Click <strong className="text-amber-300">Set Featured</strong> on any character below to activate guest trial mode.
            </p>
          </div>
        </div>
      )}

      {/* Filters Bar */}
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
          {["All", ...CATEGORIES].map((cat) => (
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
        <div className="py-16 text-center bg-[#121215] rounded-xl border border-[#27272a]">
          <Bot className="w-10 h-10 text-zinc-600 mx-auto mb-2" />
          <p className="text-white font-semibold text-sm">No characters found</p>
          <p className="text-xs text-zinc-500 mt-1">Create a character to get started.</p>
          <button
            onClick={() => { resetForm(); setShowModal(true); }}
            className="mt-4 inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-all"
          >
            <Plus className="w-4 h-4" /> Create Character
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredCharacters.map((c) => (
            <div
              key={c.id}
              className={`p-4 rounded-xl bg-[#121215] border flex flex-col justify-between gap-3 transition-all ${
                c.is_featured ? "border-indigo-500/40 shadow-sm" : "border-[#27272a] hover:border-zinc-700"
              }`}
            >
              <div className="space-y-2.5">
                <div className="flex items-start gap-3">
                  <AvatarDisplay url={c.avatar_url} name={c.name} size="lg" />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5">
                      <h3 className="text-sm font-bold text-white truncate">{c.name}</h3>
                      {c.is_featured && (
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                          Featured
                        </span>
                      )}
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

                {c.greeting && (
                  <p className="text-xs text-zinc-300 italic line-clamp-2 bg-zinc-900/60 p-2 rounded-lg border border-zinc-800">
                    &ldquo;{c.greeting}&rdquo;
                  </p>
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
                <span className="text-[10px] text-zinc-500">{c.creator_email || "System"}</span>
                <div className="flex items-center gap-1.5">
                  {!c.is_featured ? (
                    <button
                      onClick={() => handleSetFeatured(c)}
                      className="px-2.5 py-1 rounded-lg text-xs font-medium bg-zinc-900 hover:bg-indigo-500/10 text-zinc-300 hover:text-indigo-400 border border-zinc-800 hover:border-indigo-500/20 transition-all"
                    >
                      Set Featured
                    </button>
                  ) : (
                    <span className="px-2 py-1 rounded-lg text-[10px] font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                      Active
                    </span>
                  )}
                  <button
                    onClick={() => populateFormForEdit(c)}
                    className="p-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-zinc-400 hover:text-white border border-zinc-800 transition-all"
                    title="Edit"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => openDeleteDialog(c)}
                    disabled={deletingId === c.id}
                    className="p-1.5 rounded-lg bg-zinc-900 hover:bg-rose-500/10 text-zinc-500 hover:text-rose-400 border border-zinc-800 transition-all disabled:opacity-40"
                    title="Delete"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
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

            <form onSubmit={handleSubmitCharacter} className="space-y-4 text-xs font-sans">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-zinc-400 font-medium mb-1">Character Name</label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    placeholder="e.g. Lashara"
                    className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-zinc-400 font-medium mb-1">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-zinc-400 font-medium mb-1">Title / Tagline</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                  placeholder="e.g. Your Playful Anime Girlfriend 💕"
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-zinc-400 font-medium mb-1">Short Description</label>
                <input
                  type="text"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Brief summary of character persona"
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-zinc-400 font-medium mb-1">Greeting Message (First message sent to user)</label>
                <textarea
                  value={greeting}
                  onChange={(e) => setGreeting(e.target.value)}
                  rows={2}
                  placeholder="e.g. Hey cutie~ I was waiting just for you!"
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-zinc-400 font-medium mb-1">System Prompt (AI Instructions)</label>
                <textarea
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  required
                  rows={4}
                  placeholder="Detailed instructions defining tone, behavior, flirting style, and personality..."
                  className="w-full px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white font-mono focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-zinc-400 font-medium mb-1">Avatar Image URL (CDN / Direct URL)</label>
                <div className="flex items-center gap-2">
                  <input
                    type="url"
                    value={avatarUrlInput}
                    onChange={(e) => setAvatarUrlInput(e.target.value)}
                    placeholder="https://..."
                    className="flex-1 px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-white focus:outline-none focus:border-indigo-500"
                  />
                  <button
                    type="button"
                    onClick={applyAvatarUrl}
                    className="px-3 py-2 rounded-lg bg-zinc-800 text-white font-medium hover:bg-zinc-700"
                  >
                    Apply
                  </button>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-zinc-800">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-zinc-300 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-sm disabled:opacity-50"
                >
                  {submitting ? "Saving..." : editingChar ? "Update Character" : "Create Character"}
                </button>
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
