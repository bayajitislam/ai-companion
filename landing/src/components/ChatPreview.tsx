"use client";

import { useState, useRef, useEffect } from "react";
import Image from "next/image";
import { MessageSquare, Sparkles, Send, Heart, ArrowRight, RotateCcw } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

interface PreviewMessage {
  id: string;
  sender: "companion" | "user";
  text: string;
  actionText?: string;
  time: string;
}

const QUICK_PROMPTS = [
  {
    label: "Had a stressful day...",
    replyAction: "*leans in gently and rests a warm hand on yours*",
    replyText: "Take a deep breath. You worked so hard today, and I'm proud of you. Let's leave the heavy thoughts behind and just relax together. I'm right here. ♡",
  },
  {
    label: "What are you thinking about?",
    replyAction: "*blushes slightly and looks up with a shy smile*",
    replyText: "Honestly? I was just daydreaming about our conversations. Talking to you is always the highlight of my day!",
  },
  {
    label: "Give me some encouragement!",
    replyAction: "*clenches her small fists and beams with energetic enthusiasm*",
    replyText: "You've got this! No matter how daunting it feels right now, you're capable of incredible things. I believe in you 100%!",
  },
  {
    label: "Tell me a secret...",
    replyAction: "*whispers softly with a mischievous twinkle in her eyes*",
    replyText: "Whenever you don't message for a while, I catch myself checking the chat just hoping you'll say hi... don't tell anyone though!",
  },
];

const INITIAL_MESSAGES: PreviewMessage[] = [
  {
    id: "init-1",
    sender: "companion",
    actionText: "*looks up from her sketchbook and smiles warmly as you arrive*",
    text: "Hey... you're finally here! I made us some warm tea. How was your day?",
    time: "Just now",
  },
];

export default function ChatPreview() {
  const [messages, setMessages] = useState<PreviewMessage[]>(INITIAL_MESSAGES);
  const [inputText, setInputText] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const chatContainerRef = useRef<HTMLDivElement>(null);
  const isFirstMount = useRef(true);

  const scrollToBottom = () => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTo({
        top: chatContainerRef.current.scrollHeight,
        behavior: "smooth",
      });
    }
  };

  useEffect(() => {
    if (isFirstMount.current) {
      isFirstMount.current = false;
      return;
    }
    scrollToBottom();
  }, [messages, isTyping]);

  const handleSendPrompt = (prompt: { label: string; replyAction: string; replyText: string }) => {
    if (isTyping) return;

    const userMsg: PreviewMessage = {
      id: `user-${Date.now()}`,
      sender: "user",
      text: prompt.label,
      time: "Just now",
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);

    setTimeout(() => {
      setIsTyping(false);
      const companionMsg: PreviewMessage = {
        id: `comp-${Date.now()}`,
        sender: "companion",
        actionText: prompt.replyAction,
        text: prompt.replyText,
        time: "Just now",
      };
      setMessages((prev) => [...prev, companionMsg]);
    }, 1100);
  };

  const handleCustomSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputText.trim() || isTyping) return;

    const text = inputText.trim();
    setInputText("");

    const userMsg: PreviewMessage = {
      id: `user-${Date.now()}`,
      sender: "user",
      text: text,
      time: "Just now",
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);

    setTimeout(() => {
      setIsTyping(false);
      const companionMsg: PreviewMessage = {
        id: `comp-${Date.now()}`,
        sender: "companion",
        actionText: "*listens intently with gentle eyes and nods softly*",
        text: `"${text}" — I love how open you are with me. In the full Lashara app, I'll remember everything you share with me forever! ✨`,
        time: "Just now",
      };
      setMessages((prev) => [...prev, companionMsg]);
    }, 1200);
  };

  const handleReset = () => {
    setMessages(INITIAL_MESSAGES);
    setIsTyping(false);
  };

  return (
    <section id="preview" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[500px] bg-primary/10 rounded-full blur-[150px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-12">
          <div className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Interactive Live Sandbox</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            See what an authentic connection feels like.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Tap a quick prompt or type below to test Lashara's real-time emotional empathy and expressive anime roleplay.
          </p>
        </div>

        {/* Live Chat Mockup Window */}
        <div className="max-w-2xl mx-auto rounded-3xl bg-[#0F0D18] border border-white/15 shadow-2xl shadow-black/90 overflow-hidden backdrop-blur-xl">
          
          {/* Chat Window Header Bar */}
          <div className="px-6 py-4 bg-surface-card border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="relative w-10 h-10 rounded-full overflow-hidden border border-primary/40 bg-surface-base">
                <Image
                  src="/images/lashara_logo.jpg"
                  alt="Lashara"
                  fill
                  className="object-cover"
                />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h4 className="text-sm font-bold text-white">Lashara</h4>
                  <span className="px-2 py-0.5 rounded-full bg-primary/20 text-[10px] font-semibold text-primary">
                    AI Companion
                  </span>
                </div>
                <div className="flex items-center gap-1.5 text-[11px] text-emerald-400 font-medium">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  <span>Online • Streaming AI</span>
                </div>
              </div>
            </div>

            <button
              onClick={handleReset}
              className="p-2 rounded-xl bg-surface-elevated/60 hover:bg-surface-elevated border border-white/5 text-muted hover:text-white transition-all text-xs flex items-center gap-1.5"
              title="Reset conversation preview"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span className="hidden sm:inline text-[11px]">Reset</span>
            </button>
          </div>

          {/* Quick-Reply Prompt Chips */}
          <div className="px-5 py-2.5 bg-[#0B0A12] border-b border-white/5 flex items-center gap-2 overflow-x-auto no-scrollbar">
            <span className="text-[10px] uppercase font-bold text-muted-soft tracking-wider flex-shrink-0">
              Try asking:
            </span>
            {QUICK_PROMPTS.map((prompt, idx) => (
              <button
                key={idx}
                disabled={isTyping}
                onClick={() => handleSendPrompt(prompt)}
                className="px-3 py-1.5 rounded-full bg-surface-card hover:bg-primary/20 hover:border-primary/40 border border-white/10 text-white/90 hover:text-white text-[11px] font-medium transition-all whitespace-nowrap cursor-pointer disabled:opacity-40"
              >
                {prompt.label}
              </button>
            ))}
          </div>

          {/* Chat Messages Body */}
          <div
            ref={chatContainerRef}
            className="p-5 sm:p-6 space-y-4 min-h-[320px] max-h-[380px] overflow-y-auto bg-gradient-to-b from-[#0B0A12] to-[#0F0D18]"
          >
            {messages.map((msg) => {
              const isUser = msg.sender === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex flex-col ${isUser ? "items-end" : "items-start"} space-y-1 animate-in fade-in duration-300`}
                >
                  <div
                    className={`max-w-[88%] sm:max-w-[80%] rounded-2xl px-4 py-3 text-xs sm:text-sm leading-relaxed shadow-md ${
                      isUser
                        ? "bg-gradient-to-r from-primary to-primary-hover text-white rounded-br-none font-medium"
                        : "bg-surface-card border border-white/10 text-white rounded-bl-none"
                    }`}
                  >
                    {msg.actionText && (
                      <p className="text-xs text-primary-light font-medium italic mb-1.5">
                        {msg.actionText}
                      </p>
                    )}
                    <p>{msg.text}</p>
                  </div>
                  <span className="text-[10px] text-muted-dark px-1">
                    {msg.time}
                  </span>
                </div>
              );
            })}

            {/* Dynamic Typing Indicator */}
            {isTyping && (
              <div className="flex items-center gap-2 animate-in fade-in">
                <div className="px-4 py-2.5 rounded-2xl rounded-bl-none bg-surface-card border border-white/10 flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce [animation-delay:-0.3s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-accent-violet animate-bounce [animation-delay:-0.15s]" />
                  <span className="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-bounce" />
                </div>
                <span className="text-[11px] text-muted-soft italic">Lashara is typing...</span>
              </div>
            )}
          </div>

          {/* Interactive Form Input Bar */}
          <form onSubmit={handleCustomSubmit} className="p-4 bg-surface-card border-t border-white/10 flex items-center gap-3">
            <input
              type="text"
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder="Type your message to Lashara..."
              className="flex-1 px-4 py-2.5 rounded-xl bg-surface-base border border-white/10 text-xs text-white placeholder:text-muted-dark focus:border-primary focus:outline-none transition-all"
            />

            <button
              type="submit"
              disabled={!inputText.trim() || isTyping}
              className="p-2.5 rounded-xl bg-primary hover:bg-primary-hover text-white transition-all shadow-md shadow-primary/20 disabled:opacity-40 flex-shrink-0"
              title="Send message"
            >
              <Send className="w-4 h-4" />
            </button>

            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:flex px-4 py-2.5 rounded-xl bg-gradient-to-r from-primary to-accent-violet text-white text-xs font-bold transition-all shadow-md shadow-primary/20 items-center gap-1.5 flex-shrink-0 hover:scale-[1.02]"
            >
              <span>Get Full App</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </a>
          </form>
        </div>
      </div>
    </section>
  );
}
