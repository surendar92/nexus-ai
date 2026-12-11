import { useEffect, useState } from "react";
import { listDocs, type Doc, type Source } from "./api";
import Chat from "./components/Chat";
import Sources from "./components/Sources";
import Upload from "./components/Upload";

export type Citation = { sources: Source[]; active: number };

export default function App() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [citation, setCitation] = useState<Citation>({ sources: [], active: -1 });
  const [error, setError] = useState("");

  const refresh = () =>
    listDocs()
      .then((d) => {
        setDocs(d);
        setSelected((s) => s.filter((n) => d.some((x) => x.filename === n)));
        setError("");
      })
      .catch(() => setError("Cannot reach the backend. Is it running on port 8000?"));

  useEffect(() => {
    refresh();
  }, []);

  return (
    <div className="layout">
      <aside>
        <h1>Nexus AI</h1>
        {error && <p className="error">{error}</p>}
        <Upload docs={docs} selected={selected} onSelect={setSelected} onChange={refresh} />
      </aside>
      <Chat selected={selected} onCite={setCitation} />
      <Sources citation={citation} />
    </div>
  );
}
