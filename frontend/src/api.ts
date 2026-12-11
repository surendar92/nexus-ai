export type Doc = { filename: string; chunks: number };
export type Source = { source: string; page: number; chunk: number; text: string };

async function check(res: Response) {
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${res.status})`);
  }
  return res;
}

export const listDocs = async (): Promise<Doc[]> =>
  (await check(await fetch("/api/documents"))).json();

export async function uploadDoc(file: File) {
  const form = new FormData();
  form.append("file", file);
  await check(await fetch("/api/documents", { method: "POST", body: form }));
}

export async function deleteDoc(name: string) {
  await check(await fetch(`/api/documents/${encodeURIComponent(name)}`, { method: "DELETE" }));
}

type Event =
  | { type: "sources"; sources: Source[] }
  | { type: "token"; text: string }
  | { type: "error"; text: string };

/** The server sends one JSON object per line; handle each as it arrives. */
export async function ask(question: string, sources: string[], onEvent: (e: Event) => void) {
  const res = await check(
    await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, sources }),
    }),
  );
  const reader = res.body!.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split("\n");
    buffer = lines.pop()!;
    lines.filter(Boolean).forEach((l) => onEvent(JSON.parse(l)));
  }
}
