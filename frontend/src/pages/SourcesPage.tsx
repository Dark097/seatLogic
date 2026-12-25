export function SourcesPage() {
  const rows = [
    { k: "I.", title: "OR-CR SQLite Archive", meta: "426,253 rows · 2020–2026 · 147 institutes" },
    { k: "II.", title: "Official JoSAA Rule PDFs", meta: "19 PDFs · 1,471 chunks · 2021–2026" },
    { k: "III.", title: "NetworkX Knowledge Graph", meta: "536 nodes · 3,219 edges" },
    { k: "IV.", title: "Embedding Space", meta: "FastEmbed BAAI/bge-small-en-v1.5 · 384-dim" },
  ];
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6 lg:px-8">
      <div>
        <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-neutral-500">
          Transparency &amp; Provenance
        </p>
        <h1 className="mt-2 font-serif text-4xl tracking-tight text-white sm:text-5xl">
          Data Sources &amp; Methodology
        </h1>
      </div>
      <div className="divide-y divide-white/[0.08] border-y border-white/[0.08]">
        {rows.map((r) => (
          <div key={r.k} className="flex flex-col justify-between gap-2 py-5 sm:flex-row sm:items-center">
            <div className="flex items-center gap-4">
              <span className="font-mono text-xs text-neutral-500">{r.k}</span>
              <span className="text-base font-medium text-white">{r.title}</span>
            </div>
            <span className="font-mono text-xs text-neutral-400">{r.meta}</span>
          </div>
        ))}
      </div>
      <p className="text-xs leading-relaxed text-neutral-500">
        Disclaimer: Historical reconstructions based on public JoSAA archives. Always verify final choices on official JoSAA portals.
      </p>
    </div>
  );
}
