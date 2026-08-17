"use client";

import { useEffect, useState } from "react";
import { api, Character } from "@/lib/api";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import Toast from "@/components/ui/Toast";
import {
  Sparkles, Plus, Trash2, Globe, Lock, RefreshCw, Eye,
  Tag, Image as ImageIcon, Check, X, Star,
  Bot, Pencil, Upload, ExternalLink
} from "lucide-react";

const CATEGORIES = ["General", "Sci-Fi", "Philosophy", "Creative", "Anime", "Romance", "Life Coach"];

function AvatarDisplay({ url, name, size = "md" }: { url?: string | null; name: string; size?: "sm" | "md" | "lg" }) {
  const sizeClass = size === "sm" ? "w-10 h-10 text-xs" : size === "lg" ? "w-20 h-20 text-xl" : "w-14 h-14 text-sm";
  if (url && url.trim()) {
    return (
      <img
        src={url}
        alt={name}
        className={`${sizeClass} rounded-2xl object-cover border border-zinc-700 shadow-md`}
        onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
      />
    );
  }
  return (
    <div className={`${sizeClass} rounded-2xl bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center font-bold text-white border border-violet-500/30 shadow-md`}>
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
        // Edit existing character
        const res = await api.put(`/admin/characters/${editingChar.id}`, payload);
        setCharacters((prev) => prev.map((c) => (c.id === editingChar.id ? res.data : c)));
        setToast({ msg: `Character '${name}' updated successfully!`, type: "success" });
      } else {
        // Create new character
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
      setCharacters((prev) => prev.filter((c) => c.id !== char.id));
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

  const filteredCharacters = characters.filter((c) => {
    if (filterType === "public" && !c.is_public) return false;
    if (filterType === "private" && c.is_public) return false;
    if (selectedCategory !== "All" && c.category !== selectedCategory) return false;
    return true;
  });

  return (
    <div className="space-y-8 w-full">

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-violet-400" />
            Characters Vault
          </h1>
          <p className="text-sm text-zinc-400 mt-0.5">
            Create, edit, and configure AI companion characters and their CDN avatar links.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={fetchCharacters}
            disabled={loading}
            className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-zinc-600 text-white text-sm font-medium transition-all"
          >
            <RefreshCw className={`w-4 h-4 text-zinc-400 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          <button
            onClick={() => { resetForm(); setShowModal(true); }}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold shadow-lg shadow-violet-600/20 transition-all"
          >
            <Plus className="w-4 h-4" />
            New Character
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-xl p-1.5">
          {(["all", "public", "private"] as const).map((f) => {
            const labels = { all: `All (${characters.length})`, public: `Public (${characters.filter(c => c.is_public).length})`, private: `Private (${characters.filter(c => !c.is_public).length})` };
            const active = filterType === f;
            return (
              <button
                key={f}
                onClick={() => setFilterType(f)}
                className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all ${active ? "bg-white text-zinc-900 shadow-sm" : "text-zinc-400 hover:text-white"}`}
              >
                {labels[f]}
              </button>
            );
          })}
        </div>
        <div className="flex items-center gap-1.5 overflow-x-auto">
          {["All", ...CATEGORIES].map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all ${
                selectedCategory === cat
                  ? "bg-violet-600 text-white"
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
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1,2,3].map(i => (
            <div key={i} className="h-64 rounded-2xl bg-zinc-900 border border-zinc-800 animate-pulse" />
          ))}
        </div>
      ) : filteredCharacters.length === 0 ? (
        <div className="py-20 text-center">
          <Bot className="w-12 h-12 text-zinc-700 mx-auto mb-3" />
          <p className="text-white font-semibold">No characters found</p>
          <p className="text-sm text-zinc-500 mt-1">Try a different filter or create a new character.</p>
          <button
            onClick={() => { resetForm(); setShowModal(true); }}
            className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold transition-all"
          >
            <Plus className="w-4 h-4" /> Create your first character
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredCharacters.map((c) => (
            <div
              key={c.id}
              className={`p-5 rounded-2xl bg-zinc-900/80 border flex flex-col gap-4 transition-all ${
                c.is_featured ? "border-violet-500/50 shadow-lg shadow-violet-500/10" : "border-zinc-800 hover:border-zinc-700"
              }`}
            >
              {/* Card Header */}
              <div className="flex items-start gap-3">
                <AvatarDisplay url={c.avatar_url} name={c.name} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-base font-bold text-white truncate">{c.name}</h3>
                    {c.is_featured && (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-violet-500/20 text-violet-300 border border-violet-500/30">
                        <Star className="w-3 h-3" /> Featured
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-violet-400 font-medium truncate">{c.title}</p>
                  <div className="flex items-center gap-1.5 mt-1.5">
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-zinc-800 text-zinc-400 border border-zinc-700">
                      <Tag className="w-2.5 h-2.5" /> {c.category || "General"}
                    </span>
                    {c.is_public
                      ? <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"><Globe className="w-2.5 h-2.5" /> Public</span>
                      : <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20"><Lock className="w-2.5 h-2.5" /> Private</span>
                    }
                  </div>
                </div>
              </div>

              {/* Description */}
              {c.description && (
                <p className="text-xs text-zinc-400 leading-relaxed line-clamp-2">{c.description}</p>
              )}

              {/* System prompt preview */}
              <button
                onClick={() => setInspectChar(c)}
                className="text-left p-3 rounded-xl bg-zinc-950 border border-zinc-800 hover:border-zinc-700 transition-all group"
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider">System prompt</span>
                  <Eye className="w-3 h-3 text-zinc-600 group-hover:text-violet-400 transition-colors" />
                </div>
                <p className="text-xs text-zinc-400 line-clamp-2">{c.system_prompt}</p>
              </button>

              {/* Avatar URL info */}
              {c.avatar_url ? (
                <div className="flex items-center gap-2 text-xs text-zinc-500">
                  <ImageIcon className="w-3 h-3 text-emerald-400 shrink-0" />
                  <span className="truncate text-emerald-400/80">{c.avatar_url}</span>
                </div>
              ) : (
                <div className="flex items-center gap-2 text-xs text-zinc-600">
                  <ImageIcon className="w-3 h-3 shrink-0" />
                  <span>No avatar — edit to add image/GIF CDN URL</span>
                </div>
              )}

              {/* Actions */}
              <div className="flex items-center justify-between pt-1 border-t border-zinc-800">
                <span className="text-[10px] text-zinc-600">{c.creator_email || "System"}</span>
                <div className="flex items-center gap-1.5">
                  {!c.is_featured && (
                    <button
                      onClick={() => handleSetFeatured(c)}
                      className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-zinc-800 hover:bg-violet-500/20 text-zinc-400 hover:text-violet-300 border border-zinc-700 hover:border-violet-500/30 transition-all"
                    >
                      <Star className="w-3 h-3" /> Feature
                    </button>
                  )}
                  <button
                    onClick={() => populateFormForEdit(c)}
                    className="p-1.5 rounded-lg bg-zinc-800 hover:bg-violet-600/20 text-zinc-400 hover:text-violet-300 border border-zinc-700 transition-all"
                    title="Edit Character"
                  >
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => openDeleteDialog(c)}
                    disabled={deletingId === c.id}
                    className="p-1.5 rounded-lg bg-zinc-900 hover:bg-rose-500/20 text-zinc-500 hover:text-rose-400 border border-zinc-800 transition-all disabled:opacity-40"
                    title="Delete Character"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Inspect Prompt Modal */}
      {inspectChar && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
          <div className="w-full max-w-lg bg-zinc-900 border border-zinc-800 rounded-2xl shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between p-5 border-b border-zinc-800">
              <div className="flex items-center gap-3">
                <AvatarDisplay url={inspectChar.avatar_url} name={inspectChar.name} size="sm" />
                <div>
                  <h3 className="font-semibold text-white text-sm">{inspectChar.name}</h3>
                  <p className="text-xs text-zinc-500">System Prompt</p>
                </div>
              </div>
              <button onClick={() => setInspectChar(null)} className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 hover:text-white transition-all">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5 space-y-4">
              <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 text-sm text-zinc-200 leading-relaxed max-h-64 overflow-y-auto font-mono whitespace-pre-wrap">
                {inspectChar.system_prompt}
              </div>
              {inspectChar.greeting && (
                <div>
                  <p className="text-xs font-semibold text-zinc-500 mb-2">Greeting message</p>
                  <div className="p-3 rounded-xl bg-zinc-950 border border-zinc-800 text-sm text-zinc-300 italic">
                    "{inspectChar.greeting}"
                  </div>
                </div>
              )}
            </div>
            <div className="flex justify-end p-5 pt-0">
              <button
                onClick={() => setInspectChar(null)}
                className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-white rounded-xl text-sm font-medium transition-all"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create / Edit Character Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-zinc-950/80 backdrop-blur-md">
          <div className="w-full max-w-2xl bg-zinc-900 border border-zinc-800 rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">

            {/* Modal Header */}
            <div className="flex items-center justify-between p-6 border-b border-zinc-800">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-violet-500/10 border border-violet-500/20">
                  {editingChar ? <Pencil className="w-4 h-4 text-violet-400" /> : <Sparkles className="w-4 h-4 text-violet-400" />}
                </div>
                <div>
                  <h2 className="text-base font-bold text-white">
                    {editingChar ? `Edit "${editingChar.name}"` : "New Character"}
                  </h2>
                  <p className="text-xs text-zinc-500">
                    {editingChar ? "Update character persona, prompts, and avatar URL" : "All fields except Name and System Prompt are optional"}
                  </p>
                </div>
              </div>
              <button onClick={() => { setShowModal(false); resetForm(); }} className="p-1.5 rounded-lg hover:bg-zinc-800 text-zinc-400 hover:text-white transition-all">
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="overflow-y-auto flex-1">
              <form id="character-form" onSubmit={handleSubmitCharacter} className="p-6 space-y-5">

                {/* Name + Title */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 mb-1.5">
                      Name <span className="text-rose-400">*</span>
                    </label>
                    <input
                      type="text" required placeholder="e.g. Nova"
                      value={name} onChange={(e) => setName(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Title / Persona</label>
                    <input
                      type="text" placeholder="e.g. Cosmic Philosopher"
                      value={title} onChange={(e) => setTitle(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600"
                    />
                  </div>
                </div>

                {/* Avatar Section: CDN URL or File Upload */}
                <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 space-y-3">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5">
                      <ImageIcon className="w-4 h-4 text-violet-400" />
                      Avatar Image / GIF (CDN)
                    </label>
                    
                    {/* File Upload Trigger */}
                    <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-violet-600/20 hover:bg-violet-600/30 text-violet-300 border border-violet-500/30 text-xs font-medium transition-all">
                      <Upload className="w-3.5 h-3.5" />
                      {uploadingImage ? "Uploading..." : "Direct Upload File"}
                      <input type="file" accept="image/*" className="hidden" onChange={handleFileUpload} disabled={uploadingImage} />
                    </label>
                  </div>

                  <div className="flex gap-2">
                    <input
                      type="url"
                      placeholder="https://res.cloudinary.com/.../avatar.gif or custom CDN URL"
                      value={avatarUrlInput}
                      onChange={(e) => setAvatarUrlInput(e.target.value)}
                      className="flex-1 px-3.5 py-2.5 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600"
                    />
                    <button
                      type="button"
                      onClick={applyAvatarUrl}
                      disabled={!avatarUrlInput.trim()}
                      className="px-3.5 py-2.5 rounded-xl bg-zinc-800 hover:bg-violet-500/20 text-zinc-300 hover:text-violet-300 border border-zinc-700 hover:border-violet-500/30 text-sm font-medium transition-all disabled:opacity-40"
                    >
                      Preview
                    </button>
                  </div>

                  {/* Live Avatar Preview */}
                  <div className="flex items-center gap-3 pt-1">
                    <AvatarDisplay url={avatarUrl} name={name || "?"} size="lg" />
                    <div className="text-xs text-zinc-500 space-y-1">
                      {avatarUrl ? (
                        <>
                          <p className="text-emerald-400 flex items-center gap-1 font-medium">
                            <Check className="w-3 h-3" /> Avatar set
                          </p>
                          <p className="text-zinc-500 truncate max-w-[280px]">{avatarUrl}</p>
                          <button
                            type="button"
                            onClick={() => { setAvatarUrl(""); setAvatarUrlInput(""); }}
                            className="text-rose-400 hover:text-rose-300 transition-all"
                          >
                            Remove avatar
                          </button>
                        </>
                      ) : (
                        <>
                          <p className="text-zinc-400">No avatar assigned</p>
                          <p className="text-zinc-500">Paste CDN URL above or upload directly to Cloudinary/Storage</p>
                          <p className="text-zinc-600">Supports PNG, JPG, WebP, GIF</p>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* Category + Description */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Category</label>
                    <select
                      value={category} onChange={(e) => setCategory(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none transition-all"
                    >
                      {CATEGORIES.map((c) => <option key={c} value={c} className="bg-zinc-900">{c}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 mb-1.5">Short Description</label>
                    <input
                      type="text" placeholder="e.g. An upbeat astronomy companion."
                      value={description} onChange={(e) => setDescription(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600"
                    />
                  </div>
                </div>

                {/* System Prompt */}
                <div>
                  <label className="block text-xs font-semibold text-zinc-400 mb-1.5">
                    System Prompt <span className="text-rose-400">*</span>
                  </label>
                  <textarea
                    required rows={4}
                    placeholder="You are Nova, an enthusiastic astronomy companion. You speak with warmth and cosmic wonder. Always respond in a conversational tone."
                    value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600 resize-none font-mono leading-relaxed"
                  />
                  <p className="text-[11px] text-zinc-600 mt-1">This is the AI's core instructions and behavior prompt.</p>
                </div>

                {/* Greeting */}
                <div>
                  <label className="block text-xs font-semibold text-zinc-400 mb-1.5">
                    Opening Greeting <span className="text-zinc-600 font-normal">(optional)</span>
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Hey there! What shall we explore today? ✨"
                    value={greeting} onChange={(e) => setGreeting(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-zinc-950 border border-zinc-800 text-white text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500/20 transition-all placeholder:text-zinc-600"
                  />
                </div>

              </form>
            </div>

            {/* Modal Footer */}
            <div className="flex items-center justify-between p-6 border-t border-zinc-800 bg-zinc-950/50">
              <p className="text-xs text-zinc-600">
                <span className="text-rose-400">*</span> Required fields
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => { setShowModal(false); resetForm(); }}
                  className="px-4 py-2.5 rounded-xl bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-sm font-medium transition-all"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  form="character-form"
                  disabled={submitting}
                  className="px-5 py-2.5 rounded-xl bg-violet-600 hover:bg-violet-500 text-white text-sm font-semibold shadow-lg shadow-violet-600/20 transition-all disabled:opacity-60"
                >
                  {submitting ? "Saving..." : editingChar ? "Save Changes" : "Create Character"}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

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
      <Toast message={toast?.msg || null} type={toast?.type || "success"} onClose={() => setToast(null)} />
    </div>
  );
}
