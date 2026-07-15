"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { ApiError, streamChatMessage } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";
import PinkyAvatar from "./PinkyAvatar";

const SUGGESTIONS = [
  "Show my folder structure",
  "What technologies are used in this project?",
  "Explain my last commits",
  "What improvements should I make?",
];

interface Step {
  tool: string;
  label: string;
  done: boolean;
}

interface PanelSize {
  width: number;
  height: number;
}

const DEFAULT_SIZE: PanelSize = { width: 380, height: 600 };
const EXPANDED_SIZE: PanelSize = { width: 480, height: 760 };
const MIN_SIZE: PanelSize = { width: 320, height: 420 };
const MAX_SIZE: PanelSize = { width: 640, height: 860 };

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}

function SparkleIcon({ className = "h-5 w-5", solid = false }: { className?: string; solid?: boolean }) {
  const fill = solid ? "currentColor" : "url(#sparkle-gradient)";
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none">
      {!solid && (
        <defs>
          <linearGradient id="sparkle-gradient" x1="2" y1="2" x2="22" y2="22">
            <stop offset="0" stopColor="#f472b6" />
            <stop offset="0.5" stopColor="#c084fc" />
            <stop offset="1" stopColor="#818cf8" />
          </linearGradient>
        </defs>
      )}
      <path d="M11 2l2 7 7 2-7 2-2 7-2-7-7-2 7-2 2-7z" fill={fill} />
      <path d="M18 14l0.8 2.7 2.7 0.8-2.7 0.8-0.8 2.7-0.8-2.7-2.7-0.8 2.7-0.8 0.8-2.7z" fill={fill} />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
      <path
        d="M12 19V5M12 5l-6 6M12 5l6 6"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function SpinnerIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-3.5 w-3.5 shrink-0 animate-spin text-blue-500">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2.5" fill="none" opacity="0.25" />
      <path d="M21 12a9 9 0 00-9-9" stroke="currentColor" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-3.5 w-3.5 shrink-0 text-emerald-500">
      <path
        d="M5 13l4 4L19 7"
        stroke="currentColor"
        strokeWidth="2.5"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function TypingDots() {
  return (
    <div className="flex w-fit items-center gap-1 rounded-xl bg-black/5 dark:bg-blue-500/10 px-3 py-2.5">
      {[0, 150, 300].map((delay) => (
        <span
          key={delay}
          className="pinky-typing-dot h-1.5 w-1.5 rounded-full bg-black/40 dark:bg-slate-400"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </div>
  );
}

function MinimizeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
      <path d="M5 12h14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function RestoreFromMinimizeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
      <path d="M6 14l6-6 6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function ExpandIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
      <path
        d="M9 4H4v5M15 20h5v-5M4 20l6-6M20 4l-6 6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function CollapseSizeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none">
      <path
        d="M9 9H4V4M15 15h5v5M9 9L3 3M15 15l6 6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5">
      <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function ResizeGripIcon() {
  return (
    <svg viewBox="0 0 16 16" className="h-3 w-3 text-black/30 dark:text-slate-500">
      <circle cx="4" cy="12" r="1.1" fill="currentColor" />
      <circle cx="8" cy="12" r="1.1" fill="currentColor" />
      <circle cx="4" cy="8" r="1.1" fill="currentColor" />
    </svg>
  );
}

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [size, setSize] = useState<PanelSize>(DEFAULT_SIZE);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [steps, setSteps] = useState<Step[]>([]);
  const [streamingReply, setStreamingReply] = useState("");
  const streamingReplyRef = useRef("");
  const scrollRef = useRef<HTMLDivElement>(null);
  const resizeStartRef = useRef({ x: 0, y: 0, width: 0, height: 0 });

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading, steps, streamingReply, open]);

  function handleResizeMove(e: MouseEvent) {
    const dx = resizeStartRef.current.x - e.clientX;
    const dy = e.clientY - resizeStartRef.current.y;
    const maxWidth = Math.min(MAX_SIZE.width, window.innerWidth - 32);
    const maxHeight = Math.min(MAX_SIZE.height, window.innerHeight - 96);
    setSize({
      width: clamp(resizeStartRef.current.width + dx, MIN_SIZE.width, maxWidth),
      height: clamp(resizeStartRef.current.height + dy, MIN_SIZE.height, maxHeight),
    });
  }

  function handleResizeEnd() {
    window.removeEventListener("mousemove", handleResizeMove);
    window.removeEventListener("mouseup", handleResizeEnd);
    document.body.style.userSelect = "";
  }

  function handleResizeStart(e: React.MouseEvent) {
    e.preventDefault();
    resizeStartRef.current = { x: e.clientX, y: e.clientY, width: size.width, height: size.height };
    document.body.style.userSelect = "none";
    window.addEventListener("mousemove", handleResizeMove);
    window.addEventListener("mouseup", handleResizeEnd);
  }

  async function handleSend(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const history = messages;
    setMessages([...history, { role: "user", content: trimmed }]);
    setInput("");
    setError(null);
    setSteps([]);
    streamingReplyRef.current = "";
    setStreamingReply("");
    setLoading(true);

    try {
      await streamChatMessage(trimmed, history, (event) => {
        if (event.type === "tool_start") {
          setSteps((prev) => [...prev, { tool: event.tool, label: event.label, done: false }]);
        } else if (event.type === "tool_end") {
          setSteps((prev) =>
            prev.map((s) => (s.tool === event.tool && !s.done ? { ...s, done: true } : s))
          );
        } else if (event.type === "token") {
          streamingReplyRef.current += event.content;
          setStreamingReply(streamingReplyRef.current);
        } else if (event.type === "error") {
          setError(event.message);
        }
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      const finalReply = streamingReplyRef.current;
      if (finalReply.trim()) {
        setMessages((prev) => [...prev, { role: "assistant", content: finalReply }]);
      }
      streamingReplyRef.current = "";
      setStreamingReply("");
      setSteps([]);
      setLoading(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend(input);
    }
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="Open Pinky"
        className="fixed top-20 right-4 z-50 flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-pink-400 via-purple-400 to-blue-400 text-white shadow-lg shadow-purple-950/40 transition hover:brightness-110"
      >
        <SparkleIcon className="h-6 w-6" solid />
      </button>
    );
  }

  const hasMessages = messages.length > 0;
  const effectiveWidth = expanded ? EXPANDED_SIZE.width : size.width;
  const effectiveHeight = expanded ? EXPANDED_SIZE.height : size.height;

  const headerBar = (
    <div className="flex shrink-0 items-center justify-between gap-2 border-b border-black/10 dark:border-blue-400/10 px-4 py-3">
      <div className="flex min-w-0 items-center gap-2">
        <SparkleIcon className="h-4 w-4 shrink-0" />
        <p className="truncate text-sm font-medium text-black dark:text-slate-100">Pinky</p>
      </div>
      <div className="flex items-center gap-0.5">
        {!minimized && (
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            aria-label={expanded ? "Restore Pinky size" : "Expand Pinky"}
            className="rounded-md p-1.5 text-black/40 dark:text-slate-500 hover:bg-black/5 dark:hover:bg-white/10"
          >
            {expanded ? <CollapseSizeIcon /> : <ExpandIcon />}
          </button>
        )}
        <button
          type="button"
          onClick={() => setMinimized((v) => !v)}
          aria-label={minimized ? "Restore Pinky" : "Minimize Pinky"}
          className="rounded-md p-1.5 text-black/40 dark:text-slate-500 hover:bg-black/5 dark:hover:bg-white/10"
        >
          {minimized ? <RestoreFromMinimizeIcon /> : <MinimizeIcon />}
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          aria-label="Close Pinky"
          className="rounded-md p-1.5 text-black/40 dark:text-slate-500 hover:bg-black/5 dark:hover:bg-white/10"
        >
          <CloseIcon />
        </button>
      </div>
    </div>
  );

  if (minimized) {
    return (
      <div
        style={{ width: effectiveWidth, maxWidth: "calc(100vw - 2rem)" }}
        className="fixed top-20 right-4 z-50 overflow-hidden rounded-2xl border border-black/10 dark:border-blue-400/15 bg-white dark:bg-slate-900 shadow-2xl shadow-blue-950/40"
      >
        {headerBar}
      </div>
    );
  }

  return (
    <div
      style={{
        width: effectiveWidth,
        height: effectiveHeight,
        maxWidth: "calc(100vw - 2rem)",
        maxHeight: "calc(100vh - 6rem)",
      }}
      className="fixed top-20 right-4 z-50 flex flex-col overflow-hidden rounded-2xl border border-black/10 dark:border-blue-400/15 bg-white dark:bg-slate-900 shadow-2xl shadow-blue-950/40"
    >
      {headerBar}

      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4 flex flex-col gap-3">
        {!hasMessages && (
          <div className="flex flex-col gap-4">
            <div className="flex items-center gap-2">
              <PinkyAvatar className="h-8 w-8 shrink-0" />
              <p className="text-sm font-medium text-black dark:text-slate-100">
                Hi, I&apos;m Pinky! How can I assist you today?
              </p>
            </div>
            <p className="text-xs text-black/50 dark:text-slate-400">
              I can explore your GitHub repositories: folder structure, individual files, tech stack,
              and recent commits.
            </p>
            <div className="flex flex-col gap-1.5">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  onClick={() => handleSend(suggestion)}
                  className="rounded-lg border border-black/10 dark:border-blue-400/15 bg-black/[0.02] dark:bg-blue-500/5 px-3 py-2 text-left text-xs text-black/70 dark:text-slate-300 hover:bg-black/5 dark:hover:bg-blue-500/10"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${
                msg.role === "user"
                  ? "bg-blue-600 text-white dark:bg-gradient-to-r dark:from-blue-500 dark:to-indigo-500"
                  : "bg-black/5 dark:bg-blue-500/10 text-black dark:text-slate-200"
              }`}
            >
              {msg.role === "assistant" ? (
                <div className="prose-chat">
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                </div>
              ) : (
                <p className="whitespace-pre-wrap">{msg.content}</p>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="flex max-w-[85%] flex-col gap-1.5">
              {steps.map((step, i) => (
                <div
                  key={`${step.tool}-${i}`}
                  className="flex items-center gap-2 rounded-lg bg-black/5 dark:bg-blue-500/10 px-3 py-1.5 text-xs text-black/60 dark:text-slate-300"
                >
                  {step.done ? <CheckIcon /> : <SpinnerIcon />}
                  <span>{step.label}</span>
                </div>
              ))}

              {streamingReply && (
                <div className="rounded-xl bg-black/5 dark:bg-blue-500/10 px-3 py-2 text-sm text-black dark:text-slate-200">
                  <div className="prose-chat">
                    <ReactMarkdown>{streamingReply}</ReactMarkdown>
                  </div>
                </div>
              )}

              <TypingDots />
            </div>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-red-300 dark:border-red-500/30 bg-red-50 dark:bg-red-500/10 px-3 py-2 text-xs text-red-700 dark:text-red-300">
            {error}
          </div>
        )}
      </div>

      <div className="shrink-0 border-t border-black/10 dark:border-blue-400/10 p-3">
        <div className="relative">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Send a message..."
            rows={3}
            className="w-full resize-none rounded-2xl border border-black/15 dark:border-blue-400/25 bg-transparent px-3.5 py-3 pr-14 text-sm outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="button"
            onClick={() => handleSend(input)}
            disabled={loading || !input.trim()}
            aria-label="Send message"
            className="absolute bottom-2.5 right-2.5 flex h-9 w-9 items-center justify-center rounded-full bg-blue-600 text-white shadow-sm transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-gradient-to-r dark:from-blue-500 dark:to-indigo-500"
          >
            <SendIcon />
          </button>
        </div>
      </div>

      {!expanded && (
        <div
          onMouseDown={handleResizeStart}
          aria-label="Resize Pinky"
          role="separator"
          aria-orientation="vertical"
          className="absolute bottom-0 left-0 z-10 flex h-4 w-4 cursor-nesw-resize items-end justify-start p-0.5"
        >
          <ResizeGripIcon />
        </div>
      )}
    </div>
  );
}
