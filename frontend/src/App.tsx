import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useState } from "react";
import { CitationDrawer } from "./components/CitationDrawer";
import { GlossaryFloat } from "./components/GlossaryFloat";
import { Navbar, type TabId } from "./components/Navbar";
import { AdvisorPage } from "./pages/AdvisorPage";
import { DeveloperPage } from "./pages/DeveloperPage";
import { ExplorerPage } from "./pages/ExplorerPage";
import { SimulatorPage } from "./pages/SimulatorPage";
import { SourcesPage } from "./pages/SourcesPage";
import type { ChatMessage, Citation, UserProfile } from "./types";

const STORAGE_KEY = "seatlogic_option3_session_v1";

function loadSession(): {
  sessionId: string;
  messages: ChatMessage[];
  profile: UserProfile;
} {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed?.sessionId) return parsed;
    }
  } catch {
    /* ignore */
  }
  return {
    sessionId: crypto.randomUUID(),
    messages: [],
    profile: { seat_type: "OPEN", gender: "Gender-Neutral" },
  };
}

export default function App() {
  const initial = loadSession();
  const [activeTab, setActiveTab] = useState<TabId>("advisor");
  const [sessionId, setSessionId] = useState(initial.sessionId);
  const [messages, setMessages] = useState<ChatMessage[]>(initial.messages);
  const [profile, setProfile] = useState<UserProfile>(initial.profile);
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    try {
      return localStorage.getItem("seatlogic_opt3_theme") === "light" ? "light" : "dark";
    } catch {
      return "dark";
    }
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    try {
      localStorage.setItem("seatlogic_opt3_theme", theme);
    } catch {
      /* ignore */
    }
  }, [theme]);

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ sessionId, messages: messages.slice(-16), profile })
      );
    } catch {
      /* ignore */
    }
  }, [sessionId, messages, profile]);

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-[#f5f5f5]">
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
      />

      <main>
        <AnimatePresence mode="wait">
          <motion.div
            key={activeTab}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
          >
            {activeTab === "advisor" && (
              <AdvisorPage
                sessionId={sessionId}
                messages={messages}
                profile={profile}
                onMessagesChange={setMessages}
                onProfileChange={setProfile}
                onOpenCitation={setActiveCitation}
                onClearSession={() => {
                  setSessionId(crypto.randomUUID());
                  setMessages([]);
                }}
              />
            )}
            {activeTab === "explorer" && <ExplorerPage />}
            {activeTab === "simulator" && <SimulatorPage />}
            {activeTab === "sources" && <SourcesPage />}
            {activeTab === "creator" && <DeveloperPage />}
          </motion.div>
        </AnimatePresence>
      </main>

      <GlossaryFloat />
      <CitationDrawer citation={activeCitation} onClose={() => setActiveCitation(null)} />
    </div>
  );
}
