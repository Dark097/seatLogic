import type { ReactNode } from "react";

function renderInline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={i} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={i}
          className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[12px] text-neutral-200"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("_") && part.endsWith("_") && part.length > 2) {
      return (
        <em key={i} className="italic text-neutral-400">
          {part.slice(1, -1)}
        </em>
      );
    }
    return part;
  });
}

export function MarkdownText({ content }: { content: string }) {
  const blocks = content.split(/\n{2,}/);

  return (
    <div className="space-y-3 text-sm leading-relaxed text-neutral-300">
      {blocks.map((block, bIdx) => {
        const trimmed = block.trim();
        if (!trimmed) return null;

        if (trimmed.startsWith("### ")) {
          return (
            <h4 key={bIdx} className="pt-1 text-sm font-medium tracking-tight text-white">
              {renderInline(trimmed.slice(4))}
            </h4>
          );
        }

        const lines = trimmed.split("\n");
        if (lines.length >= 2 && lines[0].startsWith("|") && lines[1].includes("---")) {
          const headers = lines[0]
            .split("|")
            .slice(1, -1)
            .map((c) => c.trim());
          const rows = lines.slice(2).map((l) =>
            l
              .split("|")
              .slice(1, -1)
              .map((c) => c.trim())
          );
          return (
            <div key={bIdx} className="overflow-x-auto rounded-lg border border-white/10">
              <table className="min-w-full divide-y divide-white/10 text-xs">
                <thead className="bg-white/[0.03]">
                  <tr>
                    {headers.map((h, i) => (
                      <th
                        key={i}
                        className="px-3 py-2 text-left font-medium uppercase tracking-wider text-neutral-400"
                      >
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.06]">
                  {rows.map((row, rIdx) => (
                    <tr key={rIdx} className="hover:bg-white/[0.03]">
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} className="px-3 py-2 tabular-nums text-neutral-300">
                          {renderInline(cell)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        }

        if (trimmed.startsWith("> ")) {
          return (
            <blockquote
              key={bIdx}
              className="border-l border-white/25 bg-white/[0.03] px-3.5 py-2 text-[13px] text-neutral-400"
            >
              {renderInline(trimmed.slice(2))}
            </blockquote>
          );
        }

        if (lines.every((l) => l.trim().startsWith("- ") || l.trim().startsWith("* "))) {
          return (
            <ul key={bIdx} className="space-y-1.5 pl-4 text-sm">
              {lines.map((l, i) => (
                <li key={i} className="list-disc marker:text-neutral-600">
                  {renderInline(l.trim().slice(2))}
                </li>
              ))}
            </ul>
          );
        }

        return <p key={bIdx}>{renderInline(trimmed)}</p>;
      })}
    </div>
  );
}
