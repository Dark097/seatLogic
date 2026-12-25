import { motion } from "framer-motion";
import { ArrowUpRight, FileText, Loader2, Mic, MicOff, Send, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { sendChat } from "../api/client";
import { MarkdownText } from "../components/MarkdownText";
import type { ChatMessage, Citation, UserProfile } from "../types";

interface SpeechRecognitionEventLike {
  results: ArrayLike<{ isFinal?: boolean; 0: { transcript: string } }>;
}
interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}
type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

interface AdvisorPageProps {
  sessionId: string;
  messages: ChatMessage[];
  profile: UserProfile;
  onMessagesChange: (msgs: ChatMessage[]) => void;
  onProfileChange: (p: UserProfile) => void;
  onOpenCitation: (c: Citation) => void;
  onClearSession: () => void;
}

const STATS = [
  { k: "I.", l: "OR-CR Rows", n: "426k+" },
  { k: "II.", l: "Years Indexed", n: "07" },
  { k: "III.", l: "Official PDFs", n: "19" },
  { k: "IV.", l: "Graph Edges", n: "3.2k" },
];

const STARTERS = [
  "Which options were available with my rank 5000 OPEN in the last 3 years?",
  "What is the difference between Freeze, Float, and Slide in 2026?",
  "Which special eligibility restrictions apply to NIT+ institutions?",
  "Which eligibility rule prevents HS quota in IIT Bombay?",
];

export function AdvisorPage({
  sessionId,
  messages,
  profile,
  onMessagesChange,
  onProfileChange,
  onOpenCitation,
  onClearSession,
}: AdvisorPageProps) {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => () => recognitionRef.current?.stop(), []);

  function toggleVoiceInput() {
    setError(null);
    if (listening) {
      try {
        recognitionRef.current?.stop();
      } catch {
        /* ignore */
      }
      setListening(false);
      return;
    }
    const win = window as unknown as {
      SpeechRecognition?: SpeechRecognitionCtor;
      webkitSpeechRecognition?: SpeechRecognitionCtor;
    };
    const Recognition = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!Recognition) {
      setError("Speech-to-text is not supported in this browser. Try Chrome or Edge.");
      return;
    }
    const recognition = new Recognition();
    recognition.lang = navigator.language || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    const baseText = input.trim();

    recognition.onresult = (event) => {
      let finalChunk = "";
      let interimChunk = "";
      for (let i = 0; i < event.results.length; i++) {
        const res = event.results[i];
        const t = res[0]?.transcript ?? "";
        if (res.isFinal) finalChunk += t;
        else interimChunk += t;
      }
      const combined = `${finalChunk} ${interimChunk}`.trim();
      if (combined) setInput(baseText ? `${baseText} ${combined}` : combined);
    };
    recognition.onerror = (event) => {
      const code = event.error;
      if (code === "not-allowed" || code === "service-not-allowed") {
        setError("Microphone access is blocked. Allow permission in your browser bar.");
      } else if (code === "audio-capture") {
        setError("No microphone detected.");
      } else if (code === "network") {
        setError("Speech service couldn't connect (common in Brave/offline). Try Chrome or Edge.");
      } else if (code === "no-speech") {
        setError("No speech detected. Try speaking clearly.");
      } else if (code !== "aborted") {
        setError(`Voice input error: ${code}`);
      }
      setListening(false);
    };
    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
    try {
      recognition.start();
      setListening(true);
    } catch {
      setListening(false);
      setError("Could not start microphone.");
    }
  }

  async function handleSend(text?: string) {
    const query = (text ?? input).trim();
    if (!query || loading) return;
    setError(null);
    setInput("");
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: query,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };
    const next = [...messages, userMsg];
    onMessagesChange(next);
    setLoading(true);
    try {
      const res = await sendChat(sessionId, query, profile);
      onMessagesChange([
        ...next,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: res.answer,
          citations: res.citations,
          providerUsed: res.provider_used,
          degradedMode: res.degraded_mode,
          cacheHit: res.cache_hit,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
      if (res.user_profile) onProfileChange({ ...profile, ...res.user_profile });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not reach backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto grid max-w-7xl grid-cols-1 gap-6 px-4 py-8 sm:px-6 lg:grid-cols-12 lg:px-8">
      {/* Minimalist Candidate Profile rail */}
      <aside className="lg:col-span-3">
        <div className="sticky top-24 rounded-2xl border border-white/[0.08] bg-[#121212] p-5">
          <div className="flex items-center justify-between border-b border-white/[0.08] pb-3">
            <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-neutral-400">
              Candidate
            </span>
            <button
              onClick={onClearSession}
              className="rounded-full p-1 text-neutral-600 transition hover:text-white"
              title="Reset conversation"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="mt-4 space-y-4">
            <div>
              <label className="mb-1 flex items-center justify-between text-[11px] uppercase tracking-wider text-neutral-500">
                <span>JEE Main Rank</span>
                <span className="font-mono text-[9px] normal-case text-neutral-500">
                  NIT / IIIT / GFTI
                </span>
              </label>
              <input
                type="number"
                min={1}
                placeholder="e.g. 15000"
                value={profile.jee_main_rank ?? ""}
                onChange={(e) => {
                  const val = e.target.value ? Number(e.target.value) : undefined;
                  onProfileChange({
                    ...profile,
                    jee_main_rank: val,
                    rank: val ?? profile.jee_adv_rank,
                    rank_exam: val ? "JEE_MAIN" : profile.jee_adv_rank ? "JEE_ADVANCED" : undefined,
                  });
                }}
                className="w-full border-b border-white/15 bg-transparent py-1.5 text-sm tabular-nums text-white outline-none placeholder:text-neutral-600 focus:border-white"
              />
            </div>
            <div>
              <label className="mb-1 flex items-center justify-between text-[11px] uppercase tracking-wider text-neutral-500">
                <span>JEE Advanced Rank</span>
                <span className="font-mono text-[9px] normal-case text-neutral-500">
                  IITs only
                </span>
              </label>
              <input
                type="number"
                min={1}
                placeholder="e.g. 2500"
                value={profile.jee_adv_rank ?? ""}
                onChange={(e) => {
                  const val = e.target.value ? Number(e.target.value) : undefined;
                  onProfileChange({
                    ...profile,
                    jee_adv_rank: val,
                    rank: profile.jee_main_rank ?? val,
                    rank_exam: profile.jee_main_rank ? "JEE_MAIN" : val ? "JEE_ADVANCED" : undefined,
                  });
                }}
                className="w-full border-b border-white/15 bg-transparent py-1.5 text-sm tabular-nums text-white outline-none placeholder:text-neutral-600 focus:border-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] uppercase tracking-wider text-neutral-500">
                Category
              </label>
              <select
                value={profile.seat_type}
                onChange={(e) => onProfileChange({ ...profile, seat_type: e.target.value })}
                className="w-full border-b border-white/15 bg-[#121212] py-1.5 text-sm text-white outline-none focus:border-white"
              >
                {["OPEN", "EWS", "OBC-NCL", "SC", "ST", "OPEN (PwD)", "OBC-NCL (PwD)", "EWS (PwD)", "SC (PwD)", "ST (PwD)"].map(
                  (c) => (
                    <option key={c} value={c}>{c}</option>
                  )
                )}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] uppercase tracking-wider text-neutral-500">
                Gender Pool
              </label>
              <select
                value={profile.gender}
                onChange={(e) => onProfileChange({ ...profile, gender: e.target.value })}
                className="w-full border-b border-white/15 bg-[#121212] py-1.5 text-sm text-white outline-none focus:border-white"
              >
                <option value="Gender-Neutral">Gender-Neutral</option>
                <option value="Female-Only">Female-Only</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] uppercase tracking-wider text-neutral-500">
                Rule Year
              </label>
              <select
                value={profile.year_focus ?? ""}
                onChange={(e) =>
                  onProfileChange({
                    ...profile,
                    year_focus: e.target.value ? Number(e.target.value) : undefined,
                  })
                }
                className="w-full border-b border-white/15 bg-[#121212] py-1.5 text-sm text-white outline-none focus:border-white"
              >
                <option value="">Auto</option>
                {[2026, 2025, 2024, 2023, 2022, 2021].map((y) => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Dark Studio Chat Surface */}
      <section className="flex min-h-[calc(100vh-8.5rem)] flex-col overflow-hidden rounded-2xl border border-white/[0.08] bg-[#111111] lg:col-span-9">
        <div className="flex-1 overflow-y-auto px-6 py-8 sm:px-9">
          {messages.length === 0 ? (
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
              className="space-y-10"
            >
              <div>
                <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-neutral-500">
                  Hybrid GraphRAG · 2020–2026 Archive
                </p>
                <h1 className="mt-3 font-serif text-4xl leading-[1.08] tracking-tight text-white sm:text-5xl">
                  Ask about historical cutoffs &amp;{" "}
                  <span className="text-neutral-400">official JoSAA rules.</span>
                </h1>
              </div>

              {/* Argent-style Roman numeral stat strip */}
              <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-white/10 bg-white/10 sm:grid-cols-4">
                {STATS.map((s) => (
                  <div key={s.k} className="bg-[#141414] p-4">
                    <span className="font-mono text-[10px] text-neutral-500">{s.k}</span>
                    <p className="mt-2 text-2xl font-light tracking-tight tabular-nums text-white">
                      {s.n}
                    </p>
                    <p className="mt-0.5 text-[11px] text-neutral-500">{s.l}</p>
                  </div>
                ))}
              </div>

              {/* Hover-lighting prompt rows (mirrors Argent capability rows) */}
              <div className="divide-y divide-white/[0.08] border-y border-white/[0.08]">
                {STARTERS.map((q, idx) => (
                  <button
                    key={q}
                    onClick={() => handleSend(q)}
                    className="group flex w-full items-center justify-between gap-4 py-4 text-left text-sm text-neutral-400 opacity-75 transition-all duration-300 hover:pl-2 hover:text-white hover:opacity-100"
                  >
                    <span className="flex items-center gap-4">
                      <span className="font-mono text-[11px] text-neutral-600">
                        0{idx + 1}
                      </span>
                      <span>{q}</span>
                    </span>
                    <ArrowUpRight className="h-4 w-4 shrink-0 text-neutral-600 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-white" />
                  </button>
                ))}
              </div>
            </motion.div>
          ) : (
            <div className="space-y-6">
              {messages.map((m) => (
                <motion.div
                  key={m.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  {m.role === "user" ? (
                    <div className="max-w-xl rounded-2xl rounded-br-sm bg-white px-4 py-3 text-sm font-medium text-[#0a0a0a]">
                      {m.content}
                    </div>
                  ) : (
                    <div className="w-full max-w-3xl space-y-3 rounded-2xl border border-white/[0.08] bg-[#161616] p-5">
                      <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-wider text-neutral-500">
                        <span className="text-neutral-200">SeatLogic</span>
                        <span>· {m.timestamp}</span>
                        {m.cacheHit && <span className="text-emerald-400">· CACHED</span>}
                        {m.degradedMode && <span className="text-sky-400">· EXCERPTS</span>}
                      </div>
                      <MarkdownText content={m.content} />
                      {m.citations && m.citations.length > 0 && (
                        <div className="flex flex-wrap gap-2 border-t border-white/[0.08] pt-3">
                          {m.citations.slice(0, 4).map((c, idx) => (
                            <button
                              key={`${c.doc_id}-${c.page_num}-${idx}`}
                              onClick={() => onOpenCitation(c)}
                              className="inline-flex items-center gap-1.5 rounded-full border border-white/15 px-3 py-1 font-mono text-[11px] text-neutral-300 transition hover:border-white hover:text-white"
                            >
                              <FileText className="h-3 w-3" />
                              {c.doc_id} · p.{c.page_num}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </motion.div>
              ))}
              {loading && (
                <div className="flex items-center gap-2 font-mono text-xs text-neutral-500">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-white" />
                  Querying archive &amp; rulebooks…
                </div>
              )}
              <div ref={endRef} />
            </div>
          )}
        </div>

        {error && (
          <div className="mx-6 mb-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
            {error}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="border-t border-white/[0.08] bg-[#0e0e0e] px-5 py-4"
        >
          <div className="flex items-center gap-2 rounded-full border border-white/15 bg-[#151515] px-4 py-2 focus-within:border-white/50">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                listening ? "Listening… speak your question" : "Ask about ranks, eligibility, or rules…"
              }
              className="w-full bg-transparent text-sm text-white outline-none placeholder:text-neutral-500"
            />
            <button
              type="button"
              onClick={toggleVoiceInput}
              disabled={loading}
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border transition ${
                listening
                  ? "border-rose-400 bg-rose-500/20 text-rose-300 animate-pulse"
                  : "border-white/15 text-neutral-400 hover:border-white hover:text-white"
              }`}
              aria-label="Voice input"
            >
              {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
            </button>
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-white text-[#0a0a0a] transition hover:bg-neutral-200 disabled:opacity-30"
              aria-label="Send"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
