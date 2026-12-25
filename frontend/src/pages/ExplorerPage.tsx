import { motion } from "framer-motion";
import { Loader2, Search } from "lucide-react";
import { useState } from "react";
import { fetchRankOptions } from "../api/client";
import type { RankOptionsResponse } from "../types";

const BADGES: Record<string, string> = {
  Safe: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
  Target: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  Ambitious: "border-rose-500/30 bg-rose-500/10 text-rose-300",
};

export function ExplorerPage() {
  const [rankExam, setRankExam] = useState<"JEE_MAIN" | "JEE_ADVANCED">("JEE_MAIN");
  const [rank, setRank] = useState(15000);
  const [seatType, setSeatType] = useState("OPEN");
  const [gender, setGender] = useState("Gender-Neutral");
  const [quota, setQuota] = useState("ALL");
  const [instType, setInstType] = useState("ALL");
  const [includeArch, setIncludeArch] = useState(false);
  const [years, setYears] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<RankOptionsResponse | null>(null);

  function switchExam(next: "JEE_MAIN" | "JEE_ADVANCED") {
    setRankExam(next);
    setData(null);
    if (next === "JEE_ADVANCED") {
      setInstType("IIT");
      setQuota("AI");
      if (rank > 30000) setRank(2500);
    } else {
      setInstType("ALL");
      setQuota("ALL");
      if (rank < 3000) setRank(15000);
    }
  }

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetchRankOptions({
        rank,
        seat_type: seatType,
        gender,
        quotas: rankExam === "JEE_ADVANCED" ? ["AI"] : quota === "ALL" ? undefined : [quota],
        institute_type: rankExam === "JEE_ADVANCED" ? "IIT" : instType === "ALL" ? undefined : instType,
        rank_exam: rankExam,
        include_arch_plan: includeArch,
        lookback_years: years,
        limit: 40,
      });
      // Safety filter in case an older backend instance is still running without restart
      const filtered = res.options.filter((opt) => {
        if (rankExam === "JEE_ADVANCED") return opt.institute_type === "IIT";
        if (opt.institute_type === "IIT") return false;
        if (!includeArch) {
          const p = opt.academic_program.toLowerCase();
          if (p.includes("architecture") || p.includes("planning")) return false;
        }
        return true;
      });
      setData({ ...res, options: filtered, total_matches: filtered.length });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load options.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="font-serif text-4xl tracking-tight text-white sm:text-5xl">
            Historical Rank Explorer
          </h1>
        </div>

        {/* Crystal-clear Exam Toggle */}
        <div className="inline-flex rounded-full border border-white/15 bg-[#121212] p-1">
          <button
            type="button"
            onClick={() => switchExam("JEE_MAIN")}
            className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
              rankExam === "JEE_MAIN"
                ? "bg-white text-[#0a0a0a]"
                : "text-neutral-400 hover:text-white"
            }`}
          >
            JEE Main <span className="hidden opacity-70 sm:inline">· NIT+ / IIIT / GFTI</span>
          </button>
          <button
            type="button"
            onClick={() => switchExam("JEE_ADVANCED")}
            className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
              rankExam === "JEE_ADVANCED"
                ? "bg-white text-[#0a0a0a]"
                : "text-neutral-400 hover:text-white"
            }`}
          >
            JEE Advanced <span className="hidden opacity-70 sm:inline">· IITs only</span>
          </button>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-neutral-500">
          {rankExam === "JEE_ADVANCED"
            ? "Showing IITs only — IIT seats are allotted strictly by JEE Advanced rank under the All India (AI) quota."
            : "Showing NITs, IIEST, IIITs & GFTIs only — allotted by JEE Main rank (IITs excluded)."}
        </p>

        {rankExam === "JEE_MAIN" && (
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-neutral-400 select-none">
            <input
              type="checkbox"
              checked={includeArch}
              onChange={(e) => setIncludeArch(e.target.checked)}
              className="h-3.5 w-3.5 rounded border-white/20 accent-white"
            />
            Include B.Arch / B.Plan (Paper 2)
          </label>
        )}
      </div>

      <form
        onSubmit={handleSearch}
        className="grid grid-cols-2 gap-3 rounded-2xl border border-white/[0.08] bg-[#121212] p-4 sm:grid-cols-3 lg:grid-cols-7"
      >
        <input
          type="number"
          min={1}
          value={rank}
          onChange={(e) => setRank(Math.max(1, Number(e.target.value)))}
          placeholder={rankExam === "JEE_ADVANCED" ? "Adv Rank" : "Main Rank"}
          aria-label={rankExam === "JEE_ADVANCED" ? "JEE Advanced Rank" : "JEE Main Rank"}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-3 py-2 text-sm tabular-nums text-white outline-none focus:border-white/50"
        />
        <select
          value={seatType}
          onChange={(e) => setSeatType(e.target.value)}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm text-white outline-none"
        >
          {["OPEN", "EWS", "OBC-NCL", "SC", "ST", "OPEN (PwD)", "OBC-NCL (PwD)", "EWS (PwD)", "SC (PwD)", "ST (PwD)"].map(
            (c) => (
              <option key={c} value={c}>{c}</option>
            )
          )}
        </select>
        <select
          value={gender}
          onChange={(e) => setGender(e.target.value)}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm text-white outline-none"
        >
          <option value="Gender-Neutral">Gender-Neutral</option>
          <option value="Female-Only">Female-Only</option>
        </select>
        <select
          value={quota}
          onChange={(e) => setQuota(e.target.value)}
          disabled={rankExam === "JEE_ADVANCED"}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm text-white outline-none disabled:opacity-50"
        >
          {rankExam === "JEE_ADVANCED" ? (
            <option value="AI">AI (IIT only)</option>
          ) : (
            <>
              <option value="ALL">
                {instType === "NIT+" ? "All Quotas (HS / OS)" : "All Quotas"}
              </option>
              {instType !== "NIT+" && <option value="AI">AI</option>}
              {["HS", "OS", "GO", "JK", "LA"].map((q) => (
                <option key={q} value={q}>{q}</option>
              ))}
            </>
          )}
        </select>
        <select
          value={instType}
          onChange={(e) => {
            const nextType = e.target.value;
            setInstType(nextType);
            if (nextType === "NIT+" && quota === "AI") {
              setQuota("ALL");
            }
          }}
          disabled={rankExam === "JEE_ADVANCED"}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm text-white outline-none disabled:opacity-50"
        >
          {rankExam === "JEE_ADVANCED" ? (
            <option value="IIT">IIT only</option>
          ) : (
            <>
              <option value="ALL">All NIT+ / IIIT / GFTI</option>
              <option value="NIT+">NIT+</option>
              <option value="IIIT">IIIT</option>
              <option value="GFTI">GFTI</option>
            </>
          )}
        </select>
        <select
          value={years}
          onChange={(e) => setYears(Number(e.target.value))}
          className="rounded-lg border border-white/10 bg-[#0a0a0a] px-2.5 py-2 text-sm text-white outline-none"
        >
          <option value={3}>3 Years</option>
          <option value={5}>5 Years</option>
          <option value={7}>7 Years</option>
        </select>
        <button
          type="submit"
          disabled={loading}
          className="flex items-center justify-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-medium text-[#0a0a0a] transition hover:bg-neutral-200 disabled:opacity-40"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
          Query
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      {data && data.options.length > 0 && rank < data.options[0].avg_closing_rank && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-300">
          Your rank (<strong>{rank.toLocaleString()}</strong>) is stronger than the most competitive historical closing rank in this filter ({data.options[0].avg_closing_rank.toLocaleString()}). Showing the top programs you comfortably qualify for as <strong>Safe</strong> — that&apos;s why lower ranks below {data.options[0].avg_closing_rank.toLocaleString()} display the same top list.
        </div>
      )}

      {data && data.options.length === 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-5 py-4 text-xs leading-relaxed text-amber-300">
          No historical records matched this filter combination.
          {instType === "NIT+" && quota === "AI"
            ? " Note: NIT+ institutes do not use the All India (AI) quota — switch Quota to HS (Home State), OS (Other State), or All Quotas."
            : " Try relaxing the Quota, Category, or Lookback filters."}
        </div>
      )}

      {data && data.options.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-white/[0.08] bg-[#121212]">
          <table className="min-w-full divide-y divide-white/[0.08] text-sm">
            <thead className="bg-white/[0.02] font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              <tr>
                <th className="px-4 py-3 text-left font-medium">Institute</th>
                <th className="px-4 py-3 text-left font-medium">Program</th>
                <th className="px-4 py-3 text-left font-medium">Quota</th>
                <th className="px-4 py-3 text-right font-medium">Best CR</th>
                <th className="px-4 py-3 text-right font-medium">Avg CR</th>
                <th className="px-4 py-3 text-right font-medium">Worst CR</th>
                <th className="px-4 py-3 text-center font-medium">Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.05]">
              {data.options.map((opt, idx) => (
                <motion.tr
                  key={`${opt.institute}-${opt.academic_program}-${opt.quota}-${idx}`}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: Math.min(idx * 0.015, 0.25) }}
                  className="hover:bg-white/[0.03]"
                >
                  <td className="px-4 py-3 font-medium text-white">
                    {opt.institute}
                    <span className="block font-mono text-[10px] text-neutral-500">
                      {opt.institute_type} · {opt.min_year}–{opt.max_year}
                    </span>
                  </td>
                  <td className="max-w-xs px-4 py-3 text-neutral-400">{opt.academic_program}</td>
                  <td className="px-4 py-3 font-mono text-xs text-neutral-400">{opt.quota}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-neutral-400">
                    {opt.best_closing_rank.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right font-medium tabular-nums text-white">
                    {opt.avg_closing_rank.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums text-neutral-400">
                    {opt.worst_closing_rank.toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${BADGES[opt.chance]}`}>
                      {opt.chance}
                    </span>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
