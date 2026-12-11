import { useEffect, useRef } from "react";
import type { Citation } from "../App";

export default function Sources({ citation }: { citation: Citation }) {
  const active = useRef<HTMLElement>(null);

  useEffect(() => {
    active.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [citation]);

  return (
    <section className="sources">
      <h2>Sources</h2>
      {citation.sources.map((s, i) => {
        const isPdf = s.source.toLowerCase().endsWith(".pdf");
        return (
          <article key={i} ref={i === citation.active ? active : undefined} className={i === citation.active ? "active" : ""}>
            <strong>
              [{i + 1}] {s.source}
              {isPdf && `, page ${s.page}`}
            </strong>
            <p>{s.text}</p>
            <a href={`/api/files/${encodeURIComponent(s.source)}${isPdf ? `#page=${s.page}` : ""}`} target="_blank" rel="noreferrer">
              Open document
            </a>
          </article>
        );
      })}
    </section>
  );
}
