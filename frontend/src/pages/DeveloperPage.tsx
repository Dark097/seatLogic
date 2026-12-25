import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { ArrowUpRight, Check, Copy, Github, Linkedin, Sparkles } from "lucide-react";
import { useState, type MouseEvent } from "react";
import { Logo } from "../components/Logo";

/**
 * Update these fields with your real details (or share them in chat and I'll fill them in).
 */
export const DEVELOPER = {
  name: "Riju Jain",
  handle: "@Dark097",
  role: "Works on My Machine™ Engineer",
  location: "India",
  bio: "Designed and engineered SeatLogic from scratch—turning historical JoSAA admission data and official rulebooks into fast, verifiable decisions.",
  linkedinUrl: "https://linkedin.com/in/rijujain",
  githubUrl: "https://github.com/Dark097",
  quote: "Clarity beats guesswork — every seat, every rule, every decision.",
  quoteSub: "Built with curiosity, coffee, and zero shortcuts.",
};

export function DeveloperPage() {
  const [copied, setCopied] = useState(false);

  // Subtle 3D metallic card tilt on pointer move
  const mx = useMotionValue(0.5);
  const my = useMotionValue(0.5);
  const sx = useSpring(mx, { stiffness: 180, damping: 24 });
  const sy = useSpring(my, { stiffness: 180, damping: 24 });

  const rotateY = useTransform(sx, [0, 1], [-6, 6]);
  const rotateX = useTransform(sy, [0, 1], [6, -6]);
  const glareX = useTransform(sx, [0, 1], ["0%", "100%"]);
  const glareY = useTransform(sy, [0, 1], ["0%", "100%"]);

  function onMouseMove(e: MouseEvent<HTMLDivElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    mx.set((e.clientX - rect.left) / rect.width);
    my.set((e.clientY - rect.top) / rect.height);
  }

  function onMouseLeave() {
    mx.set(0.5);
    my.set(0.5);
  }

  async function copyLinks() {
    const text = `${DEVELOPER.name} — SeatLogic\nLinkedIn: ${DEVELOPER.linkedinUrl}\nGitHub: ${DEVELOPER.githubUrl}`;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      /* ignore clipboard restrictions */
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100vh-5rem)] max-w-5xl flex-col justify-center px-4 py-12 sm:px-6 lg:px-8">
      {/* Interactive 3D Metallic Studio Card */}
      <div style={{ perspective: 1200 }}>
        <motion.article
          onMouseMove={onMouseMove}
          onMouseLeave={onMouseLeave}
          style={{ rotateX, rotateY, transformStyle: "preserve-3d" }}
          className="relative overflow-hidden rounded-3xl border border-white/15 bg-[#121212] p-7 shadow-2xl sm:p-10"
        >
          {/* Pointer-reactive subtle sheen */}
          <motion.div
            aria-hidden="true"
            className="pointer-events-none absolute -inset-24 opacity-25 dark:opacity-30"
            style={{
              background: useTransform(
                [glareX, glareY],
                ([gx, gy]) =>
                  `radial-gradient(circle 340px at ${gx} ${gy}, rgba(255,255,255,0.28), transparent 70%)`
              ),
            }}
          />

          {/* Subtle SeatLogic monogram watermark */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute right-6 top-6 opacity-[0.12] text-white"
          >
            <Logo size={54} />
          </div>

          <div className="relative z-10 grid grid-cols-1 gap-10 lg:grid-cols-12">
            {/* Left Identity Column */}
            <div className="flex flex-col justify-between space-y-6 lg:col-span-7">
              <div>
                <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.04] px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-neutral-300">
                  <Sparkles className="h-3 w-3" />
                  Human-in-the-Loop
                </div>

                <h2 className="mt-5 font-serif text-5xl leading-[1.02] tracking-tight text-white sm:text-6xl">
                  {DEVELOPER.name}
                </h2>

                <p className="mt-5 max-w-lg text-sm leading-relaxed text-neutral-300">
                  {DEVELOPER.bio}
                </p>
              </div>

              {/* Actions */}
              <div className="flex flex-wrap items-center gap-3 pt-2">
                <a
                  href={DEVELOPER.linkedinUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="group inline-flex items-center gap-2 rounded-full bg-white px-5 py-2.5 text-xs font-medium text-[#0a0a0a] transition hover:bg-neutral-200"
                >
                  <Linkedin className="h-3.5 w-3.5" />
                  LinkedIn
                  <ArrowUpRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                </a>

                <a
                  href={DEVELOPER.githubUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="group inline-flex items-center gap-2 rounded-full border border-white/20 px-5 py-2.5 text-xs font-medium text-white transition hover:border-white hover:bg-white hover:text-[#0a0a0a]"
                >
                  <Github className="h-3.5 w-3.5" />
                  GitHub
                  <ArrowUpRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                </a>

                <button
                  onClick={copyLinks}
                  className="inline-flex items-center gap-1.5 rounded-full border border-white/10 px-4 py-2.5 font-mono text-[11px] text-neutral-400 transition hover:border-white/30 hover:text-white"
                  title="Copy profile links"
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                  {copied ? "Copied" : "Copy Card"}
                </button>
              </div>
            </div>

            {/* Right Editorial Signature Line */}
            <div className="flex flex-col justify-center lg:col-span-5 lg:border-l lg:border-white/10 lg:pl-10">
              <blockquote className="font-serif text-3xl italic leading-[1.18] tracking-tight text-white sm:text-[34px]">
                &ldquo;{DEVELOPER.quote}&rdquo;
              </blockquote>
              <div className="mt-6 flex items-center gap-3">
                <span className="h-px w-8 bg-white/30" />
                <span className="font-mono text-[11px] text-neutral-400">
                  {DEVELOPER.quoteSub}
                </span>
              </div>
            </div>
          </div>
        </motion.article>
      </div>
    </div>
  );
}
