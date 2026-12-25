import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpRight, X } from "lucide-react";
import type { Citation } from "../types";
import { Logo } from "./Logo";

interface CitationDrawerProps {
  citation: Citation | null;
  onClose: () => void;
}

export function CitationDrawer({ citation, onClose }: CitationDrawerProps) {
  return (
    <AnimatePresence>
      {citation && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-black/65 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 360, damping: 38 }}
            className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-white/10 bg-[#111111] shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-white/10 px-6 py-5">
              <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.16em] text-neutral-400">
                <Logo size={18} className="text-neutral-300" />
                Source Citation
              </div>
              <button
                onClick={onClose}
                className="rounded-full p-1.5 text-neutral-500 transition hover:bg-white/10 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex-1 space-y-6 overflow-y-auto p-6">
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-neutral-500">
                  Document
                </p>
                <h3 className="mt-1.5 font-serif text-2xl tracking-tight text-white">
                  {citation.title}
                </h3>
              </div>

              <div className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-white/10 bg-white/10">
                <div className="bg-[#141414] p-4">
                  <span className="font-mono text-[10px] uppercase text-neutral-500">Year</span>
                  <p className="mt-1 text-base font-medium tabular-nums text-white">
                    {citation.year}
                  </p>
                </div>
                <div className="bg-[#141414] p-4">
                  <span className="font-mono text-[10px] uppercase text-neutral-500">Page</span>
                  <p className="mt-1 text-base font-medium tabular-nums text-white">
                    {citation.page_num}
                  </p>
                </div>
                <div className="col-span-2 bg-[#141414] p-4">
                  <span className="font-mono text-[10px] uppercase text-neutral-500">Section</span>
                  <p className="mt-1 text-sm text-neutral-200">
                    {citation.section_heading || "General Section"}
                  </p>
                </div>
                <div className="col-span-2 bg-[#141414] p-4">
                  <span className="font-mono text-[10px] uppercase text-neutral-500">
                    Similarity
                  </span>
                  <div className="mt-2 flex items-center gap-3">
                    <div className="h-px flex-1 bg-white/15">
                      <div
                        className="h-px bg-white"
                        style={{
                          width: `${Math.min(100, Math.round((citation.score ?? 0) * 100))}%`,
                        }}
                      />
                    </div>
                    <span className="font-mono text-xs tabular-nums text-neutral-200">
                      {(citation.score ?? 0).toFixed(3)}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="border-t border-white/10 p-6">
              <a
                href={citation.source_url}
                target="_blank"
                rel="noreferrer"
                className="flex w-full items-center justify-center gap-2 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-[#0a0a0a] transition hover:bg-neutral-200"
              >
                Open Official PDF
                <ArrowUpRight className="h-4 w-4" />
              </a>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
