import { motion } from "framer-motion";
import { AlertTriangle, ArrowDown, ArrowUp, CheckCircle2, Loader2, Play, Plus, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { checkChoices, fetchInstitutes, fetchPrograms, runSimulation } from "../api/client";
import type { MistakeResponse, PreferenceItem, SimulationResponse } from "../types";

const SAMPLE_LIST: PreferenceItem[] = [
  {
    institute: "Indian Institute of Technology Delhi",
    academic_program: "Civil Engineering (4 Years, Bachelor of Technology)",
    quota: "AI",
  },
  {
    institute: "Indian Institute of Technology Bombay",
    academic_program: "Computer Science and Engineering (4 Years, Bachelor of Technology)",
    quota: "AI",
  },
];

const CATEGORIES = [
  "OPEN",
  "EWS",
  "OBC-NCL",
  "SC",
  "ST",
  "OPEN (PwD)",
  "OBC-NCL (PwD)",
  "EWS (PwD)",
  "SC (PwD)",
  "ST (PwD)",
];

export function SimulatorPage() {
  const [rank, setRank] = useState(50);
  const [year, setYear] = useState(2025);
  const [seatType, setSeatType] = useState("OPEN");
  const [gender, setGender] = useState("Gender-Neutral");
  const [prefs, setPrefs] = useState<PreferenceItem[]>(SAMPLE_LIST);

  // Cascading dropdown picker state
  const [institutes, setInstitutes] = useState<{ institute: string; institute_type: string }[]>([]);
  const [selectedInst, setSelectedInst] = useState("");
  const [programs, setPrograms] = useState<string[]>([]);
  const [selectedProg, setSelectedProg] = useState("");
  const [quotas, setQuotas] = useState<string[]>([]);
  const [selectedQuota, setSelectedQuota] = useState("");
  const [loadingProgs, setLoadingProgs] = useState(false);

  const [loading, setLoading] = useState(false);
  const [simResult, setSimResult] = useState<SimulationResponse | null>(null);
  const [mistakeResult, setMistakeResult] = useState<MistakeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchInstitutes(year)
      .then((res) => {
        if (!active) return;
        setInstitutes(res.institutes);
        if (res.institutes.length > 0 && !res.institutes.some((i) => i.institute === selectedInst)) {
          setSelectedInst(res.institutes[0].institute);
        }
      })
      .catch(() => {
        if (active) setError("Could not load institute list. Make sure backend is running with --reload.");
      });
    return () => {
      active = false;
    };
  }, [year]);

  useEffect(() => {
    if (!selectedInst) return;
    let active = true;
    setLoadingProgs(true);
    fetchPrograms(selectedInst, year)
      .then((res) => {
        if (!active) return;
        setPrograms(res.programs);
        setSelectedProg(res.programs[0] ?? "");
        setQuotas(res.quotas);
        setSelectedQuota(res.quotas[0] ?? "AI");
      })
      .catch(() => {
        if (active) {
          setPrograms([]);
          setQuotas([]);
        }
      })
      .finally(() => {
        if (active) setLoadingProgs(false);
      });
    return () => {
      active = false;
    };
  }, [selectedInst, year]);

  function addChoice() {
    if (!selectedInst || !selectedProg || !selectedQuota) return;
    setPrefs((prev) => [
      ...prev,
      {
        institute: selectedInst,
        academic_program: selectedProg,
        quota: selectedQuota,
      },
    ]);
  }

  function move(idx: number, dir: -1 | 1) {
    const t = idx + dir;
    if (t < 0 || t >= prefs.length) return;
    const copy = [...prefs];
    [copy[idx], copy[t]] = [copy[t], copy[idx]];
    setPrefs(copy);
  }

  async function handleRun() {
    setLoading(true);
    setError(null);
    try {
      const payload = { rank, preferences: prefs, year, seat_type: seatType, gender };
      const [s, m] = await Promise.all([runSimulation(payload), checkChoices(payload)]);
      setSimResult(s);
      setMistakeResult(m);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Simulation failed.");
    } finally {
      setLoading(false);
    }
  }

  const hasIIT = prefs.some((p) => p.institute.includes("Indian Institute of Technology"));
  const hasNonIIT = prefs.some((p) => !p.institute.includes("Indian Institute of Technology"));

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
      <div>
        <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-neutral-500">
          Zero-LLM · Upward-Only Upgrade Engine
        </p>
        <h1 className="mt-2 font-serif text-4xl tracking-tight text-white sm:text-5xl">
          Round-wise Simulator &amp; Mistake Checker
        </h1>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-5 rounded-2xl border border-white/[0.08] bg-[#121212] p-6 lg:col-span-6">
          {/* Candidate Config */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-neutral-500">
                Rank
              </label>
              <input
                type="number"
                min={1}
                value={rank}
                onChange={(e) => setRank(Math.max(1, Number(e.target.value)))}
                className="w-full rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm tabular-nums text-white outline-none focus:border-white/50"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-neutral-500">
                Year
              </label>
              <select
                value={year}
                onChange={(e) => setYear(Number(e.target.value))}
                className="w-full rounded-lg border border-white/10 bg-[#0a0a0a] px-2 py-2 text-sm text-white outline-none"
              >
                {[2026, 2025, 2024, 2023, 2022, 2021, 2020].map((y) => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-neutral-500">
                Category
              </label>
              <select
                value={seatType}
                onChange={(e) => setSeatType(e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-[#0a0a0a] px-2 py-2 text-sm text-white outline-none"
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-neutral-500">
                Gender
              </label>
              <select
                value={gender}
                onChange={(e) => setGender(e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-[#0a0a0a] px-2 py-2 text-sm text-white outline-none"
              >
                <option value="Gender-Neutral">Neutral</option>
                <option value="Female-Only">Female</option>
              </select>
            </div>
          </div>

          {hasIIT && hasNonIIT && (
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-300">
              Heads-up: Your list mixes <strong>IITs</strong> (JEE Advanced rank) and <strong>NIT+/IIIT/GFTIs</strong> (JEE Main rank). Simulate them separately using their respective exam rank for accurate cutoffs.
            </div>
          )}

          {/* Add Choice Picker */}
          <div className="space-y-2.5 rounded-xl border border-white/10 bg-[#0e0e0e] p-4">
            <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-neutral-400">
              Add College &amp; Program to List
            </p>
            <select
              value={selectedInst}
              onChange={(e) => setSelectedInst(e.target.value)}
              className="w-full rounded-lg border border-white/10 bg-[#151515] px-3 py-2 text-xs text-white outline-none focus:border-white/40"
            >
              {institutes.length === 0 ? (
                <option value="">Loading institutes…</option>
              ) : (
                institutes.map((i) => (
                  <option key={i.institute} value={i.institute}>
                    [{i.institute_type}] {i.institute}
                  </option>
                ))
              )}
            </select>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-12">
              <select
                value={selectedProg}
                onChange={(e) => setSelectedProg(e.target.value)}
                disabled={loadingProgs || programs.length === 0}
                className="rounded-lg border border-white/10 bg-[#151515] px-3 py-2 text-xs text-white outline-none disabled:opacity-50 sm:col-span-7"
              >
                {programs.length === 0 ? (
                  <option value="">{loadingProgs ? "Loading programs…" : "Select institute"}</option>
                ) : (
                  programs.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))
                )}
              </select>

              <select
                value={selectedQuota}
                onChange={(e) => setSelectedQuota(e.target.value)}
                disabled={quotas.length === 0}
                className="rounded-lg border border-white/10 bg-[#151515] px-2.5 py-2 text-xs text-white outline-none disabled:opacity-50 sm:col-span-2"
              >
                {quotas.map((q) => (
                  <option key={q} value={q}>{q}</option>
                ))}
              </select>

              <button
                type="button"
                onClick={addChoice}
                disabled={!selectedInst || !selectedProg || !selectedQuota}
                className="flex items-center justify-center gap-1 rounded-lg bg-white px-3 py-2 text-xs font-medium text-[#0a0a0a] transition hover:bg-neutral-200 disabled:opacity-40 sm:col-span-3"
              >
                <Plus className="h-3.5 w-3.5" />
                Add
              </button>
            </div>
          </div>

          {/* Preference List */}
          <div>
            <div className="mb-2 flex items-center justify-between">
              <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-neutral-500">
                Your Preference Order ({prefs.length})
              </span>
              {prefs.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setPrefs([]);
                    setSimResult(null);
                    setMistakeResult(null);
                  }}
                  className="font-mono text-[10px] text-neutral-500 transition hover:text-rose-400"
                >
                  Clear All
                </button>
              )}
            </div>

            {prefs.length === 0 ? (
              <div className="rounded-xl border border-dashed border-white/15 px-4 py-6 text-center text-xs text-neutral-500">
                Your preference list is empty — add colleges using the picker above.
              </div>
            ) : (
              <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                {prefs.map((p, idx) => (
                  <motion.div
                    layout
                    key={`${p.institute}-${p.academic_program}-${p.quota}-${idx}`}
                    className="flex items-center gap-3 rounded-xl border border-white/[0.08] bg-[#171717] p-3"
                  >
                    <span className="font-mono text-xs text-neutral-500">
                      {String(idx + 1).padStart(2, "0")}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-medium text-white">{p.institute}</p>
                      <p className="truncate text-[11px] text-neutral-500">
                        {p.academic_program} · <span className="font-mono">{p.quota}</span>
                      </p>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => move(idx, -1)}
                        disabled={idx === 0}
                        className="rounded p-1 text-neutral-400 hover:text-white disabled:opacity-25"
                        aria-label="Move up"
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => move(idx, 1)}
                        disabled={idx === prefs.length - 1}
                        className="rounded p-1 text-neutral-400 hover:text-white disabled:opacity-25"
                        aria-label="Move down"
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => setPrefs(prefs.filter((_, i) => i !== idx))}
                        className="rounded p-1 text-neutral-600 hover:text-rose-400"
                        aria-label="Remove"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </div>

          <button
            onClick={handleRun}
            disabled={loading || prefs.length === 0}
            className="flex w-full items-center justify-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-[#0a0a0a] transition hover:bg-neutral-200 disabled:opacity-40"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run Audit
          </button>
          {error && <p className="text-xs text-rose-400">{error}</p>}
        </div>

        {/* Right Results */}
        <div className="space-y-4 lg:col-span-6">
          {mistakeResult && (
            <div className="rounded-2xl border border-white/[0.08] bg-[#121212] p-6">
              <h2 className="flex items-center gap-2 font-mono text-xs uppercase tracking-[0.14em] text-neutral-400">
                {mistakeResult.mistake_count > 0 ? (
                  <AlertTriangle className="h-4 w-4 text-amber-400" />
                ) : (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                )}
                Issues Detected ({mistakeResult.mistake_count})
              </h2>
              <div className="mt-4 space-y-2.5">
                {mistakeResult.mistakes.length === 0 ? (
                  <p className="text-sm text-emerald-300">Clean preference ordering.</p>
                ) : (
                  mistakeResult.mistakes.map((m, i) => (
                    <div
                      key={i}
                      className="rounded-lg border border-rose-500/25 bg-rose-500/10 p-3 text-xs leading-relaxed text-rose-200"
                    >
                      <span className="font-mono font-semibold">{m.code}</span> — {m.message}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {simResult && (
            <div className="rounded-2xl border border-white/[0.08] bg-[#121212] p-6">
              <h2 className="font-mono text-xs uppercase tracking-[0.14em] text-neutral-400">
                Round Trace ({simResult.year})
              </h2>
              <div className="mt-4 divide-y divide-white/[0.06]">
                {simResult.rounds.map((r) => (
                  <div key={r.round} className="flex items-center justify-between py-3 text-xs">
                    <div>
                      <span className="font-mono text-white">R{r.round}</span>{" "}
                      <span className="ml-2 font-mono text-[10px] text-neutral-500">{r.status}</span>
                      <p className="mt-0.5 text-neutral-300">
                        {r.allocation
                          ? `#${r.preference_no} ${r.allocation.institute} — ${r.allocation.academic_program}`
                          : "No seat"}
                      </p>
                    </div>
                    {r.closing_rank && (
                      <span className="shrink-0 font-mono tabular-nums text-neutral-400">
                        CR {r.closing_rank.toLocaleString()}
                      </span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {!simResult && !mistakeResult && (
            <div className="flex min-h-[260px] flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-[#121212]/60 p-8 text-center">
              <p className="text-sm font-medium text-neutral-300">Build your list &amp; run audit</p>
              <p className="mt-1 max-w-xs text-xs text-neutral-500">
                Add colleges using the dropdowns, reorder them with ↑ / ↓, then click Run Audit to detect mistakes and trace every round.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
