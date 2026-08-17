"use client";

import { useEffect, useState, useRef } from "react";
import { api, Character } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import { Sparkles, Plus, Trash2, Globe, Lock, RefreshCw, Eye, Tag, Image as ImageIcon, Upload, Check, Terminal } from "lucide-react";

const CATEGORIES = ["General", "Sci-Fi", "Philosophy", "Creative", "Anime", "Romance", "Life Coach"];

const AVATAR_PRESETS = [
  { label: "Stargazer", url: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=400&q=80" },
  { label: "Philosopher", url: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=400&q=80" },
  { label: "Artist", url: "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=400&q=80" },
  { label: "Anime Style", url: "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?w=400&q=80" },
  { label: "Tech Guide", url: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=400&q=80" },
  { label: "Creative Writer", url: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=400&q=80" },
];

export default function CharactersPage() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterType, setFilterType] = useState<"all" | "public" | "private">("all");
  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [showModal, setShowModal] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);

  // File Upload State
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploadingImage, setUploadingImage] = useState(false);

  // Confirm Modal State
  const [dialog, setDialog] = useState<{
    isOpen: boolean;
    title: string;
    description: string;
    confirmText: string;
    onConfirm: () => void;
  }>({
    isOpen: false,
    title: "",
    description: "",
    confirmText: "",
    onConfirm: () => {},
  });

  // Prompt View Modal State
  const [inspectChar, setInspectChar] = useState<Character | null>(null);

  // New public system character form state
  const [name, setName] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [greeting, setGreeting] = useState("");
  const [category, setCategory] = useState("General");
  const [avatarUrl, setAvatarUrl] = useState(AVATAR_PRESETS[0].url);
  const [creating, setCreating] = useState(false);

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

  useEffect(() => {
    fetchCharacters();
  }, []);

  const handleCustomFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingImage(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await api.post("/uploads/avatar", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setAvatarUrl(res.data.avatar_url);
      setToast({ msg: "Custom avatar uploaded to Cloud CDN successfully!", type: "success" });
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to upload image.", type: "error" });
    } finally {
      setUploadingImage(false);
    }
  };

  const handleCreateCharacter = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const res = await api.post("/characters", {
        name,
        title,
        description,
        system_prompt: systemPrompt,
        greeting,
        category,
        avatar_url: avatarUrl,
        is_public: true,
      });
      setCharacters((prev) => [res.data, ...prev]);
      setShowModal(false);
      setName("");
      setTitle("");
      setDescription("");
      setSystemPrompt("");
      setGreeting("");
      setCategory("General");
      setToast({ msg: `Character '${res.data.name}' created successfully!`, type: "success" });
    } catch (err) {
      setToast({ msg: "Failed to create system character.", type: "error" });
    } finally {
      setCreating(false);
    }
  };

  const openDeleteDialog = (char: Character) => {
    setDialog({
      isOpen: true,
      title: "Delete AI Companion Character",
      description: `Are you sure you want to delete character '${char.name}'? This will remove the character from search and active conversations.`,
      confirmText: "Delete Character",
      onConfirm: () => executeDeleteCharacter(char),
    });
  };

  const executeDeleteCharacter = async (char: Character) => {
    setDeletingId(char.id);
    try {
      await api.delete(`/admin/characters/${char.id}`);
      setCharacters((prev) => prev.filter((c) => c.id !== char.id));
      setToast({ msg: `Character '${char.name}' deleted successfully.`, type: "success" });
    } catch (err) {
      setToast({ msg: "Failed to delete character.", type: "error" });
    } finally {
      setDeletingId(null);
      setDialog((prev) => ({ ...prev, isOpen: false }));
    }
  };

  const handleSetFeatured = async (character: Character) => {
    try {
      await api.put(`/admin/characters/${character.id}`, {
        is_featured: true,
        is_active: true,
      });
      setToast({ msg: `${character.name} is now set as the active Featured Guest Waifu!`, type: "success" });
      fetchCharacters();
    } catch (err: any) {
      setToast({ msg: err.response?.data?.detail || "Failed to set featured character.", type: "error" });
    }
  };

  const filteredCharacters = characters.filter((c) => {
    if (filterType === "public" && !c.is_public) return false;
    if (filterType === "private" && c.is_public) return false;
    if (selectedCategory !== "All" && c.category !== selectedCategory) return false;
    return true;
  });

  return (
    <div className="space-y-8 w-full font-mono">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-6 font-sans">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>AI Personality Registry & Prompt Telemetry</span>
          </div>
          <h1 className="text-3xl font-black text-white tracking-tight flex items-center gap-3">
            <Sparkles className="w-8 h-8 text-cyan-400" />
            System Characters Vault
          </h1>
          <p className="text-xs text-zinc-400 mt-1 font-mono">
            Manage public default AI characters, Cloud CDN avatar files, preset galleries, and system prompt instructions.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchCharacters}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-cyan-500/50 text-zinc-200 text-xs font-mono font-bold transition-all shadow-md"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button
            onClick={() => setShowModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold shadow-lg shadow-cyan-600/20 border border-cyan-400/30 transition-all"
          >
            <Plus className="w-4 h-4" />
            Create System Character
          </button>
        </div>
      </div>

      {/* Filter Tabs & Category Filter */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 font-mono text-xs">
        <div className="p-2 rounded-xl bg-[#0E0E12]/90 border border-zinc-800 flex items-center gap-2 w-max shadow-xl">
          <button
            onClick={() => setFilterType("all")}
            className={`px-4 py-2 rounded-lg font-bold transition-all ${
              filterType === "all"
                ? "bg-cyan-600 text-white shadow-md border border-cyan-400/30"
                : "text-zinc-400 hover:text-white"
            }`}
          >
            All Characters ({characters.length})
          </button>
          <button
            onClick={() => setFilterType("public")}
            className={`px-4 py-2 rounded-lg font-bold transition-all ${
              filterType === "public"
                ? "bg-emerald-600 text-white shadow-md border border-emerald-400/30"
                : "text-zinc-400 hover:text-emerald-400"
            }`}
          >
            Public Defaults ({characters.filter((c) => c.is_public).length})
          </button>
          <button
            onClick={() => setFilterType("private")}
            className={`px-4 py-2 rounded-lg font-bold transition-all ${
              filterType === "private"
                ? "bg-purple-600 text-white shadow-md border border-purple-400/30"
                : "text-zinc-400 hover:text-purple-400"
            }`}
          >
            User Private ({characters.filter((c) => !c.is_public).length})
          </button>
        </div>

        {/* Category Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto font-mono">
          {["All", ...CATEGORIES].map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                selectedCategory === cat
                  ? "bg-zinc-100 text-zinc-950 shadow-sm"
                  : "bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-white"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Characters Card Grid */}
      {loading ? (
        <div className="text-zinc-500 py-12 text-center text-xs">Loading character telemetry...</div>
      ) : filteredCharacters.length === 0 ? (
        <div className="p-12 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 text-center text-zinc-400 shadow-xl">
          <Sparkles className="w-12 h-12 text-zinc-500 mx-auto mb-3" />
          <p className="font-bold text-white">No Character Telemetry Records</p>
          <p className="text-xs text-zinc-500 mt-1">Adjust category filters or add a new system character.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 font-sans">
          {filteredCharacters.map((c) => (
            <div
              key={c.id}
              className={`p-6 rounded-2xl bg-[#0E0E12]/90 border ${
                c.is_featured
                  ? "border-emerald-500/60 shadow-xl shadow-emerald-500/10"
                  : "border-zinc-800 hover:border-cyan-500/40"
              } flex flex-col justify-between transition-all shadow-xl font-mono relative overflow-hidden`}
            >
              {c.is_featured && (
                <div className="absolute top-0 right-0 bg-emerald-500 text-zinc-950 font-mono text-[9px] font-black px-3 py-1 rounded-bl-xl uppercase tracking-wider shadow-md">
                  ⭐ Active Featured Guest Waifu
                </div>
              )}
              <div>
                <div className="flex items-start justify-between mb-4">
                  {c.avatar_url ? (
                    <img
                      src={c.avatar_url}
                      alt={c.name}
                      className="w-12 h-12 rounded-xl object-cover border border-cyan-400/40 shadow-md"
                    />
                  ) : (
                    <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-cyan-600 to-indigo-600 text-white flex items-center justify-center font-bold text-sm border border-cyan-400/40 shadow-md">
                      {c.name.substring(0, 2).toUpperCase()}
                    </div>
                  )}

                  <div className="flex flex-col items-end gap-2">
                    <div className="flex items-center gap-1.5">
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[10px] font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                        <Tag className="w-3 h-3" /> {c.category || "General"}
                      </span>
                      {c.is_public ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[10px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                          <Globe className="w-3 h-3" /> Public
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[10px] font-bold bg-purple-500/10 text-purple-400 border border-purple-500/30">
                          <Lock className="w-3 h-3" /> Private
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {c.is_featured ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 font-mono">
                          FEATURED
                        </span>
                      ) : (
                        <button
                          onClick={() => handleSetFeatured(c)}
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-bold bg-zinc-800 hover:bg-emerald-500/20 text-zinc-400 hover:text-emerald-300 border border-zinc-700 hover:border-emerald-500/30 transition-colors"
                        >
                          ⭐ Set Featured
                        </button>
                      )}
                      <button
                        onClick={() => openDeleteDialog(c)}
                        disabled={deletingId === c.id}
                        className="p-1.5 rounded-lg bg-zinc-900 hover:bg-rose-500/20 text-zinc-400 hover:text-rose-400 transition-colors border border-zinc-800"
                        title="Delete Character"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>

                <h3 className="text-lg font-black text-white font-mono">{c.name}</h3>
                <p className="text-xs font-bold text-cyan-400 mb-2 font-mono">{c.title}</p>
                <span className="text-[10px] text-zinc-500 block mb-3 font-mono">
                  Owner: <strong className="text-zinc-300">{c.creator_email || "System Default"}</strong>
                </span>
                <p className="text-xs text-zinc-400 line-clamp-2 mb-4 font-sans">{c.description || "No description provided."}</p>

                <div
                  onClick={() => setInspectChar(c)}
                  className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-[11px] font-mono text-zinc-300 line-clamp-3 mb-4 cursor-pointer hover:border-cyan-500/40 transition-colors"
                >
                  <span className="text-zinc-500 text-[10px] font-bold block mb-1 flex items-center justify-between">
                    <span>[SYSTEM PROMPT]</span>
                    <Eye className="w-3 h-3 text-cyan-400" />
                  </span>
                  {c.system_prompt}
                </div>
              </div>

              {c.greeting && (
                <div className="text-xs text-zinc-400 border-t border-zinc-800/80 pt-3 font-mono">
                  <span className="text-zinc-500 text-[10px] font-bold uppercase block mb-1">[GREETING PREAMBLE]</span>
                  &ldquo;{c.greeting}&rdquo;
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Inspect Prompt Modal */}
      {inspectChar && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md font-mono">
          <div className="p-6 rounded-2xl bg-[#0E0E12] border border-zinc-800 w-full max-w-lg space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <h3 className="font-bold text-white flex items-center gap-2 text-sm">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                {inspectChar.name} — System Prompt Inspector
              </h3>
              <button onClick={() => setInspectChar(null)} className="text-zinc-400 hover:text-white">✕</button>
            </div>
            <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 font-mono text-xs text-zinc-200 leading-relaxed max-h-96 overflow-y-auto">
              {inspectChar.system_prompt}
            </div>
            <div className="flex justify-end">
              <button
                onClick={() => setInspectChar(null)}
                className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-cyan-600/20 border border-cyan-400/30"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md font-mono">
          <div className="p-8 rounded-2xl bg-[#0E0E12] border border-zinc-800 w-full max-w-2xl space-y-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-cyan-400" />
                Add New Public System Character
              </h2>
              <button onClick={() => setShowModal(false)} className="text-zinc-400 hover:text-white">✕</button>
            </div>

            <form onSubmit={handleCreateCharacter} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">Character Name</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Nova"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">Title / Persona</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Cosmic Philosopher"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                  />
                </div>
              </div>

              {/* Avatar Selection */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider flex items-center gap-1.5">
                    <ImageIcon className="w-3.5 h-3.5 text-cyan-400" />
                    Avatar Image Selection
                  </label>
                  <input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleCustomFileUpload}
                    accept="image/*"
                    className="hidden"
                  />
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploadingImage}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-bold shadow-lg shadow-cyan-600/20 border border-cyan-400/30 transition-all"
                  >
                    <Upload className="w-3.5 h-3.5" />
                    {uploadingImage ? "Uploading..." : "Upload File"}
                  </button>
                </div>

                {/* Preset Avatar Gallery */}
                <div className="grid grid-cols-6 gap-2 pt-1">
                  {AVATAR_PRESETS.map((preset) => {
                    const isSelected = avatarUrl === preset.url;
                    return (
                      <button
                        key={preset.url}
                        type="button"
                        onClick={() => setAvatarUrl(preset.url)}
                        className={`relative rounded-xl overflow-hidden border-2 transition-all group ${
                          isSelected ? "border-cyan-500 ring-2 ring-cyan-500/40 scale-105" : "border-transparent opacity-70 hover:opacity-100"
                        }`}
                        title={preset.label}
                      >
                        <img src={preset.url} alt={preset.label} className="w-full h-14 object-cover" />
                        {isSelected && (
                          <div className="absolute top-1 right-1 p-0.5 rounded-full bg-cyan-600 text-white">
                            <Check className="w-3 h-3" />
                          </div>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c} className="bg-zinc-950 text-white">{c}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">Description</label>
                  <input
                    type="text"
                    placeholder="e.g. Enthusiastic astronomy companion."
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">System Prompt</label>
                <textarea
                  required
                  rows={3}
                  placeholder="e.g. You are Nova. Respond with optimism and cosmic metaphors."
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                ></textarea>
              </div>

              <div>
                <label className="block text-xs font-bold text-zinc-400 uppercase tracking-wider mb-1">Initial Greeting Message</label>
                <input
                  type="text"
                  placeholder="e.g. Greetings! What cosmic topic shall we explore?"
                  value={greeting}
                  onChange={(e) => setGreeting(e.target.value)}
                  className="w-full px-4 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs font-mono focus:border-cyan-500 outline-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t border-zinc-800">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 bg-zinc-900 hover:bg-zinc-800 text-zinc-300 rounded-xl text-xs font-bold border border-zinc-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="px-6 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-cyan-600/20 border border-cyan-400/30"
                >
                  {creating ? "Creating..." : "Create System Character"}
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
        variant="danger"
        loading={!!deletingId}
        onConfirm={dialog.onConfirm}
        onClose={() => setDialog((prev) => ({ ...prev, isOpen: false }))}
      />

      {/* Toast Notification */}
      <Toast
        message={toast?.msg || null}
        type={toast?.type || "success"}
        onClose={() => setToast(null)}
      />
    </div>
  );
}
