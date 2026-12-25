import { motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useState } from "react";
import { Logo } from "./Logo";

export type TabId = "advisor" | "explorer" | "simulator" | "sources" | "creator";

interface NavbarProps {
  activeTab: TabId;
  onTabChange: (tab: TabId) => void;
  theme: "dark" | "light";
  onToggleTheme: () => void;
}

const TABS: { id: TabId; roman: string; label: string }[] = [
  { id: "advisor", roman: "I.", label: "Advisor" },
  { id: "explorer", roman: "II.", label: "College Finder" },
  { id: "simulator", roman: "III.", label: "Choice Checker" },
  { id: "sources", roman: "IV.", label: "Sources" },
  { id: "creator", roman: "V.", label: "Creator" },
];

export function Navbar({ activeTab, onTabChange, theme, onToggleTheme }: NavbarProps) {
  const [gold, setGold] = useState(false);

  return (
    <header className="sticky top-0 z-30 border-b border-white/[0.08] bg-[#0a0a0a]/85 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* SeatLogic custom logo + silver/gold wordmark */}
        <button
          onClick={() => onTabChange("advisor")}
          className="flex items-center gap-2 text-left text-white focus:outline-none"
        >
          <Logo size={26} gold={gold} className="transition-colors" />
          <span className="flex items-center gap-0.5">
            <span className="text-[17px] font-medium tracking-[-0.03em] text-white">
              SeatLogic
            </span>
            <span
              onClick={(e) => {
                e.stopPropagation();
                setGold((g) => !g);
              }}
              className={`cursor-pointer text-[11px] font-medium transition-colors ${
                gold ? "text-[#d4af37]" : "text-neutral-500"
              }`}
              title="Silver / Gold"
            >
              ®
            </span>
          </span>
        </button>

        {/* Minimal hairline navigation */}
        <nav className="hidden items-center gap-7 md:flex" aria-label="Primary navigation">
          {TABS.map(({ id, roman, label }) => {
            const active = activeTab === id;
            return (
              <button
                key={id}
                onClick={() => onTabChange(id)}
                className={`relative flex items-center gap-1.5 py-2 text-[13px] font-medium tracking-tight transition-opacity ${
                  active ? "text-white opacity-100" : "text-neutral-400 opacity-70 hover:opacity-100"
                }`}
              >
                <span className="font-mono text-[10px] text-neutral-500">{roman}</span>
                {label}
                {active && (
                  <motion.span
                    layoutId="studio-nav-line"
                    transition={{ type: "spring", stiffness: 380, damping: 34 }}
                    className={`absolute inset-x-0 -bottom-[17px] h-[1px] ${
                      gold ? "bg-[#d4af37]" : "bg-white"
                    }`}
                  />
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          <button
            onClick={onToggleTheme}
            className="flex h-8 w-8 items-center justify-center rounded-full border border-white/20 text-neutral-400 transition hover:border-white hover:text-white"
            title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            aria-label="Toggle light or dark mode"
          >
            {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          </button>
          <button
            onClick={() => onTabChange("simulator")}
            className="hidden rounded-full border border-white/20 px-4 py-1.5 text-xs font-medium text-white transition hover:border-white hover:bg-white hover:text-[#0a0a0a] sm:inline-flex"
          >
            Run Audit
          </button>
        </div>
      </div>

      {/* Mobile tab strip */}
      <div className="flex items-center gap-4 overflow-x-auto border-t border-white/[0.06] px-4 py-2.5 md:hidden">
        {TABS.map(({ id, roman, label }) => (
          <button
            key={id}
            onClick={() => onTabChange(id)}
            className={`shrink-0 text-xs font-medium ${
              activeTab === id ? "text-white" : "text-neutral-500"
            }`}
          >
            <span className="mr-1 font-mono text-[10px]">{roman}</span>
            {label}
          </button>
        ))}
      </div>
    </header>
  );
}
