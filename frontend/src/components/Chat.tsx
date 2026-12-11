import { useState, type FormEvent } from "react";
import type { Citation } from "../App";
import { ask, type Source } from "../api";

type Turn = { question: string; answer: string; sources: Source[] };

export default function Chat({ selected, onCite }: { selected: string[]; onCite: (c: Citation) => void }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const update = (change: (t: Turn) => Turn) =>
    setTurns((all) => [...all.slice(0, -1), change(all[all.length - 1])]);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const question = input.trim();
    if (!question || busy) return;
    setInput("");
    setBusy(true);
    setTurns((all) => [...all, { question, answer: "", sources: [] }]);
    try {
      await ask(question, selected, (event) => {
        if (event.type === "sources") {
          update((t) => ({ ...t, sources: event.sources }));
          onCite({ sources: event.sources, active: -1 });
        } else {
          update((t) => ({ ...t, answer: t.answer + event.text }));
        }
      });
    } catch (err) {
      update((t) => ({ ...t, answer: (err as Error).message }));
    }
    setBusy(false);
  }

  /** Turn [1] markers in the answer into buttons that show the passage. */
  const render = (t: Turn) =>
    t.answer.split(/(\[\d+\])/).map((part, i) => {
      const n = Number(/^\[(\d+)\]$/.exec(part)?.[1]) - 1;
      return t.sources[n] ? (
        <button key={i} className="cite" onClick={() => onCite({ sources: t.sources, active: n })}>
          {n + 1}
        </button>
      ) : (
        part
      );
    });

  return (
    <main>
      <div className="turns">
        {turns.length === 0 && <p className="muted">Upload a document, then ask a question about it.</p>}
        {turns.map((t, i) => (
          <div key={i}>
            <p className="question">{t.question}</p>
            <div className="answer">{t.answer ? render(t) : "Thinking…"}</div>
          </div>
        ))}
      </div>
      <form onSubmit={submit}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask about your documents" />
        <button disabled={busy}>Ask</button>
      </form>
    </main>
  );
}
