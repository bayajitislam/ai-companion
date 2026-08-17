"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { api, Character } from "@/lib/api";
import {
  MessageSquareText,
  Send,
  Cpu,
  Bot,
  User,
  Info,
  Zap,
  Globe,
  Lock,
  Trash2,
  Terminal,
  Radio,
  RefreshCw,
  Activity,
} from "lucide-react";

interface ChatMessage {
  id: string;
  sender: "user" | "assistant";
  content: string;
  tokens_used?: number;
  created_at?: string;
  isStreaming?: boolean;
}

export default function ChatStudioPage() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [selectedChar, setSelectedChar] = useState<Character | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState("");
  const [loadingChars, setLoadingChars] = useState(true);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sending, setSending] = useState(false);
  const [showPromptInfo, setShowPromptInfo] = useState(false);
  const [sessionTokens, setSessionTokens] = useState(0);

  // Chat Protocol Mode State
  const [chatMode, setChatMode] = useState<"websocket" | "rest">("websocket");
  const [wsConnected, setWsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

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
  }, []);

  // Connect to FastAPI WebSocket Stream
  const connectWebSocket = useCallback((convId: string) => {
    cleanupWebSocket();

    const token = typeof window !== "undefined" ? localStorage.getItem("admin_token") : null;
    if (!token) return;

    const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";
    const wsBase = apiBase.replace(/^http/, "ws").replace(/\/api\/v1\/?$/, "");
    const wsUrl = `${wsBase}/api/v1/ws/conversations/${convId}?token=${encodeURIComponent(token)}`;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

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
      };

      ws.onclose = () => {
        setWsConnected(false);
      };
    } catch (err) {
      console.error("Failed to initialize WebSocket", err);
      setWsConnected(false);
    }
  }, [cleanupWebSocket]);

  // Fetch all system characters
  useEffect(() => {
    const loadCharacters = async () => {
      setLoadingChars(true);
      try {
        const res = await api.get("/characters");
        setCharacters(res.data);
        if (res.data.length > 0) {
          openCharacterChatRoom(res.data[0]);
        }
      } catch (err) {
        console.error("Failed to load characters", err);
      } finally {
        setLoadingChars(false);
      }
    };
    loadCharacters();
    return () => cleanupWebSocket();
  }, [cleanupWebSocket]);

  // Open persistent chat room
  const openCharacterChatRoom = async (character: Character) => {
    setSelectedChar(character);
    setLoadingHistory(true);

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

      if (chatMode === "websocket") {
        connectWebSocket(convId);
      }
    } catch (err: any) {
      console.error("Failed to open chat room", err);
    } finally {
      setLoadingHistory(false);
    }
  };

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
    if (chatMode === "websocket" && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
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
          content: "Error: Failed to connect to Gemini AI backend service.",
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="h-[calc(100vh-6rem)] flex flex-col space-y-4 w-full font-mono">
      {/* Top Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800/80 pb-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 font-bold uppercase tracking-wider mb-1">
            <Terminal className="w-4 h-4 text-cyan-500" />
            <span>AI Model Real-Time Streaming Environment</span>
          </div>
          <h1 className="text-2xl font-black text-white tracking-tight flex items-center gap-3 font-sans">
            <MessageSquareText className="w-7 h-7 text-cyan-400" />
            AI Companion Chat Testing Studio
          </h1>
          <p className="text-xs text-zinc-400">
            Real-time WebSocket token streaming & HTTP REST fallback. Test production AI companion responses.
          </p>
        </div>

        <div className="flex items-center gap-3 font-mono">
          {/* Protocol Switcher */}
          <div className="p-1 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center gap-1">
            <button
              onClick={() => handleModeSwitch("websocket")}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                chatMode === "websocket"
                  ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 shadow-sm"
                  : "text-zinc-400 hover:text-white"
              }`}
            >
              <Radio className={`w-3.5 h-3.5 ${wsConnected ? "text-emerald-400 animate-pulse" : "text-zinc-500"}`} />
              <span>WebSocket Stream</span>
            </button>
            <button
              onClick={() => handleModeSwitch("rest")}
              className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                chatMode === "rest"
                  ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/40 shadow-sm"
                  : "text-zinc-400 hover:text-white"
              }`}
            >
              <Globe className="w-3.5 h-3.5 text-cyan-400" />
              <span>REST API</span>
            </button>
          </div>

          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs font-bold text-emerald-400">
            <Cpu className="w-4 h-4 text-emerald-400" />
            <span>Tokens: {sessionTokens.toLocaleString()}</span>
          </div>
        </div>
      </div>

      {/* Main Studio Grid */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-12 gap-6 min-h-0">
        {/* Left Column: Character Selector Panel (4 cols) */}
        <div className="md:col-span-4 p-4 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 flex flex-col space-y-3 min-h-0 shadow-xl font-mono">
          <h2 className="text-xs font-bold text-zinc-400 uppercase tracking-wider px-2">
            Character Telemetry Rooms ({characters.length})
          </h2>

          <div className="flex-1 overflow-y-auto space-y-2 pr-1">
            {loadingChars ? (
              <div className="text-xs text-zinc-500 p-4 text-center">Loading characters...</div>
            ) : (
              characters.map((c) => {
                const isSelected = selectedChar?.id === c.id;
                return (
                  <button
                    key={c.id}
                    onClick={() => openCharacterChatRoom(c)}
                    className={`w-full p-3.5 rounded-xl text-left border transition-all flex items-start gap-3 ${
                      isSelected
                        ? "bg-cyan-600/20 text-white border-cyan-500/50 shadow-lg shadow-cyan-600/10"
                        : "bg-zinc-950/80 border-zinc-800 hover:border-zinc-700 text-zinc-300"
                    }`}
                  >
                    <div
                      className={`w-10 h-10 rounded-xl font-bold flex items-center justify-center text-xs flex-shrink-0 border ${
                        isSelected
                          ? "bg-cyan-500/20 text-cyan-300 border-cyan-400/40"
                          : "bg-zinc-900 text-zinc-400 border-zinc-800"
                      }`}
                    >
                      {c.name.substring(0, 2).toUpperCase()}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-xs truncate text-white">{c.name}</span>
                        {c.is_public ? (
                          <Globe className="w-3 h-3 text-emerald-400" />
                        ) : (
                          <Lock className="w-3 h-3 text-purple-400" />
                        )}
                      </div>
                      <span className="text-[11px] block truncate text-zinc-400">
                        {c.title}
                      </span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Interactive Chat Room (8 cols) */}
        <div className="md:col-span-8 p-6 rounded-2xl bg-[#0E0E12]/90 border border-zinc-800 flex flex-col min-h-0 shadow-xl relative overflow-hidden font-mono">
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
                          : "bg-amber-500/20 text-amber-400 border-amber-500/30"
                      }`}>
                        {wsConnected ? "WS: CONNECTED" : "WS: CONNECTING..."}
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
