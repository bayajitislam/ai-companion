"use client";

import { Suspense, useEffect, useRef, useState, useCallback } from "react";
import { useSearchParams } from "next/navigation";
import { api, Character, formatApiError, getApiBaseUrl } from "@/lib/api";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import {
  MessageSquareText,
  Send,
  Cpu,
  Bot,
  User,
  Info,
  Globe,
  Lock,
  Trash2,
  Radio,
  Activity,
  Search,
} from "lucide-react";

interface ChatMessage {
  id: string;
  sender: "user" | "assistant";
  content: string;
  tokens_used?: number;
  created_at?: string;
  isStreaming?: boolean;
}

function ChatStudioContent() {
  const searchParams = useSearchParams();
  const targetCharacterId = searchParams.get("characterId");
  const [characters, setCharacters] = useState<Character[]>([]);
  const [charSearch, setCharSearch] = useState("");
  const [selectedChar, setSelectedChar] = useState<Character | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState("");
  const [loadingChars, setLoadingChars] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [showPromptInfo, setShowPromptInfo] = useState(false);
  const [sessionTokens, setSessionTokens] = useState(0);

  // Chat Protocol Mode State (REST default works reliably on Vercel & local; WebSocket optional)
  const [chatMode, setChatMode] = useState<"websocket" | "rest">("rest");
  const chatModeRef = useRef<"websocket" | "rest">("rest");
  const [wsConnected, setWsConnected] = useState(false);
  const [wsUnavailable, setWsUnavailable] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatModeRef.current = chatMode;
  }, [chatMode]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  // Clean up WebSocket connection when unmounting or switching conversations
  const cleanupWebSocket = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setWsConnected(false);
    setWsUnavailable(false);
  }, []);

  // Connect to FastAPI WebSocket Stream
  const connectWebSocket = useCallback((convId: string) => {
    cleanupWebSocket();

    const token = typeof window !== "undefined" ? localStorage.getItem("admin_token") : null;
    if (!token) return;

    const apiBase = getApiBaseUrl();
    const wsBase = apiBase.replace(/^http/, "ws").replace(/\/api\/v1\/?$/, "");
    const wsUrl = `${wsBase}/api/v1/ws/conversations/${convId}`;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        ws.send(JSON.stringify({ type: "auth", token }));
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "authenticated") {
            setWsConnected(true);
            setWsUnavailable(false);
            return;
          }

          if (data.type === "chunk") {
            // Append token chunk in real time to streaming assistant message
            setMessages((prev) => {
              const lastMsg = prev[prev.length - 1];
              if (lastMsg && lastMsg.sender === "assistant" && lastMsg.isStreaming) {
                return [
                  ...prev.slice(0, -1),
                  { ...lastMsg, content: lastMsg.content + data.content },
                ];
              } else {
                return [
                  ...prev,
                  {
                    id: Date.now().toString(),
                    sender: "assistant",
                    content: data.content,
                    isStreaming: true,
                  },
                ];
              }
            });
          } else if (data.type === "done") {
            // Streaming finished
            setMessages((prev) => {
              const lastMsg = prev[prev.length - 1];
              if (lastMsg && lastMsg.sender === "assistant") {
                return [
                  ...prev.slice(0, -1),
                  {
                    ...lastMsg,
                    id: data.message_id || lastMsg.id,
                    content: data.full_content || lastMsg.content,
                    tokens_used: data.tokens_used,
                    isStreaming: false,
                  },
                ];
              }
              return prev;
            });

            if (data.tokens_used) {
              setSessionTokens((prev) => prev + data.tokens_used);
            }
            setSending(false);
          } else if (data.type === "error") {
            console.error("WebSocket Error Frame:", data.message);
            setMessages((prev) => [
              ...prev,
              {
                id: Date.now().toString(),
                sender: "assistant",
                content: `WebSocket Error: ${data.message}`,
              },
            ]);
            setSending(false);
          }
        } catch (err) {
          console.error("Failed to parse WebSocket frame", err);
        }
      };

      ws.onerror = (err) => {
        console.warn("WebSocket connection state notice:", err);
        setWsConnected(false);
        setWsUnavailable(true);
      };

      ws.onclose = () => {
        setWsConnected(false);
        setWsUnavailable(true);
      };
    } catch (err) {
      console.error("Failed to initialize WebSocket", err);
      setWsConnected(false);
      setWsUnavailable(true);
    }
  }, [cleanupWebSocket]);

  // Open persistent chat room
  const openCharacterChatRoom = useCallback(async (character: Character) => {
    setSelectedChar(character);
    setLoadingHistory(true);
    cleanupWebSocket();

    try {
      const res = await api.post("/conversations", { character_id: character.id });
      const convId = res.data.id;
      setConversationId(convId);

      const msgRes = await api.get(`/conversations/${convId}/messages`);
      const loadedMessages = msgRes.data.map((m: any) => ({
        id: m.id,
        sender: m.sender,
        content: m.content,
        tokens_used: m.tokens_used,
        created_at: m.created_at,
        isStreaming: false,
      }));

      setMessages(loadedMessages);

      const totalTokens = loadedMessages.reduce(
        (sum: number, m: ChatMessage) => sum + (m.tokens_used || 0),
        0
      );
      setSessionTokens(totalTokens);

      if (chatModeRef.current === "websocket") {
        connectWebSocket(convId);
      }
    } catch (err: any) {
      console.error("Failed to open chat room", err);
    } finally {
      setLoadingHistory(false);
    }
  }, [cleanupWebSocket, connectWebSocket]);

  // Fetch all active characters (admin endpoint includes public & private) and open target character
  useEffect(() => {
    const loadCharacters = async () => {
      setLoadingChars(true);
      try {
        let charList: Character[] = [];
        try {
          const adminRes = await api.get("/admin/characters");
          charList = (adminRes.data || []).filter((c: Character) => !c.is_deleted && c.is_active !== false);
        } catch {
          const publicRes = await api.get("/characters");
          charList = publicRes.data || [];
        }
        setCharacters(charList);
        if (charList.length > 0) {
          const matched = targetCharacterId
            ? charList.find((c) => c.id === targetCharacterId)
            : null;
          openCharacterChatRoom(matched || charList[0]);
        }
      } catch (err) {
        console.error("Failed to load characters", err);
      } finally {
        setLoadingChars(false);
      }
    };
    loadCharacters();
    return () => cleanupWebSocket();
  }, [cleanupWebSocket, openCharacterChatRoom, targetCharacterId]);

  // Re-connect WebSocket if mode changes
  const handleModeSwitch = (mode: "websocket" | "rest") => {
    setChatMode(mode);
    if (mode === "websocket" && conversationId) {
      connectWebSocket(conversationId);
    } else {
      cleanupWebSocket();
    }
  };

  const handleClearHistory = async () => {
    if (!conversationId || !selectedChar) return;
    if (!confirm(`Are you sure you want to clear chat history with ${selectedChar.name}?`)) return;

    try {
      await api.delete(`/conversations/${conversationId}`);
      await openCharacterChatRoom(selectedChar);
    } catch (err) {
      console.error("Failed to clear chat history", err);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputMessage.trim() || !conversationId || sending) return;

    const userText = inputMessage.trim();
    setInputMessage("");

    const tempUserMsg: ChatMessage = {
      id: Date.now().toString(),
      sender: "user",
      content: userText,
    };

    setMessages((prev) => [...prev, tempUserMsg]);
    setSending(true);

    // MODE 1: WEBSOCKET REAL-TIME STREAMING
    if (chatMode === "websocket" && wsConnected && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify({ content: userText }));
      } catch (err) {
        console.error("WebSocket Send Error, falling back to REST", err);
        sendViaREST(userText);
      }
    } else {
      // MODE 2: REST API FALLBACK
      sendViaREST(userText);
    }
  };

  const sendViaREST = async (userText: string) => {
    try {
      const res = await api.post(`/conversations/${conversationId}/messages`, {
        content: userText,
      });

      const aiMsg: ChatMessage = {
        id: res.data.id,
        sender: "assistant",
        content: res.data.content,
        tokens_used: res.data.tokens_used,
        created_at: res.data.created_at,
        isStreaming: false,
      };

      setMessages((prev) => [...prev, aiMsg]);
      if (res.data.tokens_used) {
        setSessionTokens((prev) => prev + res.data.tokens_used);
      }
    } catch (err: any) {
      console.error("Failed to send message via REST", err);
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          sender: "assistant",
          content: `Error: ${formatApiError(err, "Something went wrong while generating a reply.")}`,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="h-[calc(100vh-6rem)] flex flex-col space-y-4 w-full">

      <PageHeader
        title="AI Chat Sandbox"
        description="Real-time WebSocket token streaming & HTTP REST fallback. Test production AI companion responses."
        eyebrow="Chat Testing Studio"
        icon={<MessageSquareText className="w-5 h-5" />}
        actions={
          <div className="flex items-center gap-2">
            {/* Protocol Switcher */}
            <div className="p-1 rounded-xl bg-zinc-900 border border-[var(--border)] flex items-center gap-1">
              <button
                onClick={() => handleModeSwitch("websocket")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
                  chatMode === "websocket"
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-zinc-400 hover:text-white"
                }`}
              >
                <Radio className={`w-3.5 h-3.5 ${wsConnected ? "text-white animate-pulse" : ""}`} />
                WebSocket
              </button>
              <button
                onClick={() => handleModeSwitch("rest")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-1.5 ${
                  chatMode === "rest"
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-zinc-400 hover:text-white"
                }`}
              >
                <Globe className="w-3.5 h-3.5" />
                REST API
              </button>
            </div>
            {/* Session token counter */}
            <Badge variant="info">
              <Cpu className="w-3 h-3" />
              {sessionTokens.toLocaleString()} tokens
            </Badge>
          </div>
        }
      />

      {/* Main Studio Grid */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-12 gap-4 min-h-0">
        {/* Left Column: Character Selector Panel (4 cols) */}
        <div className="md:col-span-4 p-4 rounded-2xl bg-[var(--surface)] border border-[var(--border)] flex flex-col space-y-3 min-h-0 shadow-sm">
          <h2 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider px-2">
            Characters ({characters.length})
          </h2>

          <div className="relative">
            <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Filter characters..."
              value={charSearch}
              onChange={(e) => setCharSearch(e.target.value)}
              className="w-full pl-8 pr-3 py-2 rounded-xl bg-zinc-950/60 border border-[var(--border)] text-xs text-white placeholder:text-zinc-500 focus:border-indigo-500 outline-none"
            />
          </div>

          <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
            {loadingChars ? (
              <div className="text-xs text-zinc-500 p-4 text-center">Loading characters...</div>
            ) : (
              characters
                .filter((c) => !charSearch.trim() || c.name.toLowerCase().includes(charSearch.trim().toLowerCase()))
                .map((c) => {
                const isSelected = selectedChar?.id === c.id;
                return (
                  <button
                    key={c.id}
                    onClick={() => openCharacterChatRoom(c)}
                    className={`w-full p-3 rounded-xl text-left border transition-all flex items-start gap-3 ${
                      isSelected
                        ? "bg-indigo-500/12 text-white border-indigo-500/30 shadow-sm"
                        : "bg-zinc-950/60 border-[var(--border)] hover:border-zinc-600 text-zinc-300"
                    }`}
                  >
                    <div
                      className={`w-9 h-9 rounded-xl font-bold flex items-center justify-center text-xs flex-shrink-0 border ${
                        isSelected
                          ? "bg-indigo-500/20 text-indigo-300 border-indigo-400/30"
                          : "bg-zinc-900 text-zinc-400 border-zinc-800"
                      }`}
                    >
                      {c.name.substring(0, 2).toUpperCase()}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-xs truncate text-white">{c.name}</span>
                        {c.is_public ? (
                          <Globe className="w-3 h-3 text-emerald-400" />
                        ) : (
                          <Lock className="w-3 h-3 text-zinc-500" />
                        )}
                      </div>
                      <span className="text-[11px] block truncate text-zinc-400">{c.title}</span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Interactive Chat Room (8 cols) */}
        <div className="md:col-span-8 p-6 rounded-2xl bg-[var(--surface)] border border-[var(--border)] flex flex-col min-h-0 shadow-sm relative overflow-hidden">
          {/* Chat Header */}
          {selectedChar && (
            <div className="p-4 border-b border-zinc-800/80 bg-zinc-950/80 flex items-center justify-between rounded-xl mb-4">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-cyan-600 to-indigo-600 text-white font-bold flex items-center justify-center text-xs shadow-md border border-cyan-400/30">
                  {selectedChar.name.substring(0, 2).toUpperCase()}
                </div>
                <div>
                  <h3 className="font-bold text-white text-xs flex items-center gap-2">
                    {selectedChar.name}
                    {chatMode === "websocket" && (
                      <span className={`px-2 py-0.5 rounded text-[10px] border ${
                        wsConnected
                          ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                          : wsUnavailable
                          ? "bg-zinc-800 text-zinc-300 border-zinc-700"
                          : "bg-amber-500/20 text-amber-400 border-amber-500/30"
                      }`}>
                        {wsConnected ? "WS: CONNECTED" : wsUnavailable ? "WS UNAVAILABLE (REST)" : "WS: CONNECTING..."}
                      </span>
                    )}
                  </h3>
                  <span className="text-[11px] text-cyan-400">{selectedChar.title}</span>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowPromptInfo(!showPromptInfo)}
                  className="p-2 rounded-xl text-zinc-400 hover:text-cyan-400 hover:bg-zinc-900 transition-colors border border-zinc-800"
                  title="Toggle System Prompt Inspector"
                >
                  <Info className="w-4 h-4" />
                </button>
                <button
                  onClick={handleClearHistory}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 text-xs font-bold transition-colors"
                  title="Clear Chat Room History"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Clear Room
                </button>
              </div>
            </div>
          )}

          {/* System Prompt Banner */}
          {showPromptInfo && selectedChar && (
            <div className="p-3 bg-cyan-500/10 border border-cyan-500/30 rounded-xl text-xs text-cyan-300 mb-4">
              <strong className="block text-[10px] uppercase font-bold text-cyan-400 mb-1">
                [SYSTEM INSTRUCTION PROMPT]
              </strong>
              {selectedChar.system_prompt}
            </div>
          )}

          {/* Message Stream Canvas */}
          <div className="flex-1 p-4 overflow-y-auto space-y-4">
            {loadingHistory ? (
              <div className="text-center text-xs text-zinc-500 py-12">Loading chat history...</div>
            ) : (
              messages.map((m) => {
                const isUser = m.sender === "user";
                return (
                  <div
                    key={m.id}
                    className={`flex items-start gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}
                  >
                    <div
                      className={`w-8 h-8 rounded-xl flex items-center justify-center text-xs font-bold flex-shrink-0 shadow-sm border ${
                        isUser
                          ? "bg-zinc-900 border-zinc-800 text-zinc-300"
                          : "bg-cyan-600/20 border-cyan-400/30 text-cyan-400"
                      }`}
                    >
                      {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                    </div>

                    <div className={`max-w-[75%] space-y-1`}>
                      <div
                        className={`p-3.5 rounded-xl text-xs leading-relaxed font-sans ${
                          isUser
                            ? "bg-cyan-600 text-white rounded-tr-none shadow-lg shadow-cyan-600/20 font-mono"
                            : "bg-zinc-950 border border-zinc-800 text-zinc-100 rounded-tl-none font-mono"
                        }`}
                      >
                        {m.content}
                        {m.isStreaming && (
                          <span className="inline-block w-2 h-4 ml-1 bg-cyan-400 animate-pulse" />
                        )}
                      </div>

                      {m.tokens_used && m.tokens_used > 0 ? (
                        <span className="text-[10px] text-zinc-500 font-mono block px-1">
                          [TOKENS: {m.tokens_used}]
                        </span>
                      ) : null}
                    </div>
                  </div>
                );
              })
            )}

            {sending && messages.length > 0 && messages[messages.length - 1].sender === "user" && (
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-xl bg-cyan-600/20 border border-cyan-400/30 text-cyan-400 flex items-center justify-center font-bold text-xs">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="p-3.5 rounded-xl bg-zinc-950 border border-zinc-800 text-xs text-cyan-400 flex items-center gap-2">
                  <Activity className="w-3.5 h-3.5 animate-spin text-cyan-400" />
                  <span>Gemini AI stream initializing...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Message Input Footer */}
          <form onSubmit={handleSendMessage} className="p-3 border-t border-zinc-800 bg-zinc-950 flex items-center gap-2 rounded-xl mt-4">
            <input
              type="text"
              placeholder={`Send message to ${selectedChar?.name || "character"}...`}
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              disabled={sending || !conversationId}
              className="flex-1 px-4 py-3 rounded-xl bg-zinc-900 border border-zinc-800 text-white text-xs focus:border-cyan-500 outline-none font-mono"
            />
            <button
              type="submit"
              disabled={sending || !inputMessage.trim() || !conversationId}
              className="p-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl transition-all shadow-lg shadow-cyan-600/20 disabled:opacity-40 border border-cyan-400/30"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

export default function ChatStudioPage() {
  return (
    <Suspense fallback={<div className="p-6 text-xs text-zinc-400">Loading AI Chat Studio...</div>}>
      <ChatStudioContent />
    </Suspense>
  );
}
