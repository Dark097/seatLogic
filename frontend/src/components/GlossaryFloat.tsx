import { AnimatePresence, motion } from "framer-motion";
import { BookMarked, GripHorizontal, Minus, X } from "lucide-react";
import { useRef, useState } from "react";

interface TermGroup {
  heading: string;
  terms: { abbr: string; full: string }[];
}

const TERM_GROUPS: TermGroup[] = [
  {
    heading: "Rank Terms",
    terms: [
      { abbr: "OR", full: "Opening Rank (first student admitted)" },
      { abbr: "CR", full: "Closing Rank (last student admitted)" },
      { abbr: "P", full: "Preparatory Course Rank (e.g. 44P)" },
    ],
  },
  {
    heading: "Seat Categories",
    terms: [
      { abbr: "OPEN", full: "Open / Unreserved (General Merit)" },
      { abbr: "EWS", full: "Economically Weaker Section" },
      { abbr: "OBC-NCL", full: "Other Backward Classes – Non-Creamy Layer" },
      { abbr: "SC", full: "Scheduled Caste" },
      { abbr: "ST", full: "Scheduled Tribe" },
      { abbr: "PwD", full: "Persons with Disabilities (applies to all above)" },
    ],
  },
  {
    heading: "Quotas",
    terms: [
      { abbr: "AI", full: "All India Quota (used by IITs & some GFTIs)" },
      { abbr: "HS", full: "Home State Quota (NIT+)" },
      { abbr: "OS", full: "Other State Quota (NIT+)" },
      { abbr: "GO", full: "Goa State Quota" },
      { abbr: "JK", full: "Jammu & Kashmir Quota" },
      { abbr: "LA", full: "Ladakh Quota" },
    ],
  },
  {
    heading: "Institute Types",
    terms: [
      { abbr: "IIT", full: "Indian Institute of Technology" },
      { abbr: "NIT+", full: "NITs, IIEST Shibpur, IIITs & Other-GFTIs" },
      { abbr: "IIIT", full: "Indian Institute of Information Technology" },
      { abbr: "GFTI", full: "Government Funded Technical Institute" },
    ],
  },
];

export function GlossaryFloat() {
  const [open, setOpen] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const [pos, setPos] = useState({ x: 24, y: 92 });
  const dragRef = useRef<{ startX: number; startY: number; origX: number; origY: number } | null>(
    null
  );

  function onPointerDown(e: React.PointerEvent) {
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      startX: e.clientX,
      startY: e.clientY,
      origX: pos.x,
      origY: pos.y,
    };
  }

  function onPointerMove(e: React.PointerEvent) {
    if (!dragRef.current) return;
    const dx = e.clientX - dragRef.current.startX;
    const dy = e.clientY - dragRef.current.startY;
    const nextX = Math.max(8, Math.min(window.innerWidth - 96, dragRef.current.origX + dx));
    const nextY = Math.max(8, Math.min(window.innerHeight - 56, dragRef.current.origY + dy));
    setPos({ x: nextX, y: nextY });
  }

  function onPointerUp() {
    dragRef.current = null;
  }

  if (!open) {
    return (
      <button
        onClick={() => {
          setOpen(true);
          setMinimized(false);
        }}
        className="glass-mirror fixed bottom-5 right-5 z-40 flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium text-neutral-900 transition hover:scale-105 dark:text-white"
        aria-label="Open glossary sidebar"
      >
        <BookMarked className="h-3.5 w-3.5" />
        Terms Guide
      </button>
    );
  }

  return (
    <motion.aside
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      style={{ right: undefined, left: pos.x, top: pos.y }}
      className="glass-mirror fixed z-40 w-72 overflow-hidden rounded-2xl text-neutral-900 dark:text-white"
    >
      {/* Drag Handle Header */}
      <div
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
        className="flex cursor-grab items-center justify-between border-b border-black/10 px-3.5 py-2.5 active:cursor-grabbing dark:border-white/10"
      >
        <div className="flex items-center gap-2 select-none">
          <GripHorizontal className="h-3.5 w-3.5 opacity-60" />
          <span className="font-mono text-[10px] font-medium uppercase tracking-[0.16em]">
            Terms Guide
          </span>
        </div>
        <div className="flex items-center gap-1" onPointerDown={(e) => e.stopPropagation()}>
          <button
            onClick={() => setMinimized((m) => !m)}
            className="rounded p-1 opacity-65 transition hover:bg-black/10 hover:opacity-100 dark:hover:bg-white/10"
            aria-label="Minimize glossary"
          >
            <Minus className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => setOpen(false)}
            className="rounded p-1 opacity-65 transition hover:bg-black/10 hover:opacity-100 dark:hover:bg-white/10"
            aria-label="Close glossary"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Expandable Glass Content */}
      <AnimatePresence initial={false}>
        {!minimized && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="max-h-[65vh] space-y-4 overflow-y-auto px-3.5 py-3 text-[11px]"
          >
            {TERM_GROUPS.map((group) => (
              <div key={group.heading}>
                <p className="mb-1.5 font-mono text-[9px] font-semibold uppercase tracking-[0.16em] opacity-60">
                  {group.heading}
                </p>
                <div className="space-y-1.5">
                  {group.terms.map((t) => (
                    <div key={t.abbr} className="flex items-baseline gap-2 leading-snug">
                      <span className="w-14 shrink-0 font-mono text-[10px] font-semibold">
                        {t.abbr}
                      </span>
                      <span className="opacity-85">{t.full}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
            <p className="border-t border-black/10 pt-2 text-[10px] opacity-55 dark:border-white/10">
              Drag the top bar to move anywhere.
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.aside>
  );
}
