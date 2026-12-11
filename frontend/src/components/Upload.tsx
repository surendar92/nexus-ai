import { useState } from "react";
import { deleteDoc, uploadDoc, type Doc } from "../api";

type Props = {
  docs: Doc[];
  selected: string[];
  onSelect: (names: string[]) => void;
  onChange: () => void;
};

export default function Upload({ docs, selected, onSelect, onChange }: Props) {
  const [status, setStatus] = useState("");

  async function upload(files: File[]) {
    const failed: string[] = [];
    for (const file of files) {
      setStatus(`Processing ${file.name}…`);
      try {
        await uploadDoc(file);
      } catch (e) {
        failed.push(`${file.name}: ${(e as Error).message}`);
      }
      onChange();
    }
    setStatus(failed.join("; "));
  }

  const toggle = (name: string) =>
    onSelect(selected.includes(name) ? selected.filter((n) => n !== name) : [...selected, name]);

  return (
    <>
      <label className="upload">
        Upload documents
        <input
          type="file"
          multiple
          accept=".pdf,.docx,.txt,.md"
          onChange={(e) => {
            upload(Array.from(e.target.files ?? []));
            e.target.value = "";
          }}
        />
      </label>
      {status && <p className="muted">{status}</p>}
      <p className="muted">Tick documents to search only those. None ticked means all.</p>
      <ul>
        {docs.map((d) => (
          <li key={d.filename}>
            <label>
              <input type="checkbox" checked={selected.includes(d.filename)} onChange={() => toggle(d.filename)} />
              <span>{d.filename}</span>
              <small>{d.chunks} chunks</small>
            </label>
            <button
              className="link"
              aria-label={`Delete ${d.filename}`}
              onClick={() => confirm(`Delete ${d.filename}?`) && deleteDoc(d.filename).then(onChange)}
            >
              ✕
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}
