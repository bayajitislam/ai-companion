"use client";

import { useState, useEffect } from "react";
import Image from "next/image";
import { MessageSquare, Sparkles, Send, Heart, MoreVertical, ArrowRight } from "lucide-react";
import { APP_CONFIG } from "@/lib/config";

interface PreviewMessage {
  id: string;
  sender: "companion" | "user";
  text: string;
  actionText?: string;
  time: string;
}

const PREVIEW_SCRIPT: PreviewMessage[] = [
  {
    id: "1",
    sender: "companion",
    text: "Hey... you're finally here. I was starting to wonder where you went.",
    actionText: "*looks up from her sketchbook and smiles warmly*",
    time: "9:42 PM",
  },
  {
    id: "2",
    sender: "user",
    text: "Sorry. Today was exhausting from start to finish.",
    time: "9:43 PM",
  },
  {
    id: "3",
    sender: "companion",
    text: "Then forget about today for a while. Let me make you some warm chamomile tea. Tell me what happened — I'm all ears.",
    actionText: "*gently sets her sketchbook aside and leans in close*",
    time: "9:43 PM",
  },
  {
    id: "4",
    sender: "user",
    text: "Thanks, Akari. Just hearing your voice helps a lot.",
    time: "9:44 PM",
  },
  {
    id: "5",
    sender: "companion",
    text: "You don't ever have to carry everything alone when I'm here. Rest your head for a minute, okay? ♡",
    actionText: "*softly places a hand over yours*",
    time: "9:44 PM",
  },
];

export default function ChatPreview() {
  const [visibleCount, setVisibleCount] = useState<number>(2);
  const [isTyping, setIsTyping] = useState<boolean>(false);

  useEffect(() => {
    const interval = setInterval(() => {
      setIsTyping(true);
      setTimeout(() => {
        setIsTyping(false);
        setVisibleCount((prev) => (prev < PREVIEW_SCRIPT.length ? prev + 1 : 2));
      }, 1400);
    }, 4500);

    return () => clearInterval(interval);
  }, []);

  return (
    <section id="preview" className="py-24 relative bg-surface-base border-t border-white/5 overflow-hidden">
      {/* Background glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[500px] bg-primary/10 rounded-full blur-[150px] pointer-events-none -z-10" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Section Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4 mb-16">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary/10 border border-primary/20 text-xs font-semibold text-primary">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Interactive Experience</span>
          </div>

          <h2 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold text-white tracking-tight">
            See what a conversation feels like.
          </h2>

          <p className="text-base sm:text-lg text-muted">
            Expressive anime roleplay, nuanced emotional reactions, and conversations that evolve naturally.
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
                    Companion
                  </span>
                </div>
                <div className="flex items-center gap-1 text-[11px] text-emerald-400">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  <span>Online • Streaming AI</span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2 text-muted">
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-white/5 border border-white/5">
                50 / 50 Free Msgs
              </span>
            </div>
          </div>

          {/* Chat Messages Body */}
          <div className="p-6 space-y-4 min-h-[360px] max-h-[420px] overflow-y-auto flex flex-col justify-end bg-gradient-to-b from-[#0B0A12] to-[#0F0D18]">
            {PREVIEW_SCRIPT.slice(0, visibleCount).map((msg) => {
              const isUser = msg.sender === "user";
              return (
                <div
                  key={msg.id}
                  className={`flex flex-col ${isUser ? "items-end" : "items-start"} space-y-1 animate-in fade-in duration-300`}
                >
                  <div
                    className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-xs sm:text-sm leading-relaxed shadow-md ${
                      isUser
                        ? "bg-gradient-to-r from-primary to-primary-hover text-white rounded-br-none"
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
                <span className="text-[11px] text-muted-soft italic">Akari is typing...</span>
              </div>
            )}
          </div>

          {/* Fake Input Footer */}
          <div className="p-4 bg-surface-card border-t border-white/10 flex items-center justify-between gap-3">
            <div className="flex-1 px-4 py-2.5 rounded-xl bg-surface-base border border-white/10 text-xs text-muted-dark flex items-center justify-between">
              <span>Type your message to Akari...</span>
              <Send className="w-4 h-4 text-muted-soft" />
            </div>

            <a
              href={APP_CONFIG.playStoreUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-5 py-2.5 rounded-xl bg-primary hover:bg-primary-hover text-white text-xs font-bold transition-all shadow-md shadow-primary/20 flex items-center gap-1.5 flex-shrink-0"
            >
              <span>Download to Chat</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
