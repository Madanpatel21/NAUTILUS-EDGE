"""Manual corpus loading and chunking.

Default corpus: the markdown files in `copilot/manuals/` (shipped demo
corpus — synthetic simulator-profile excerpts, see copilot/README.md).
Additional real manuals can be dropped in via the NAUTILUS_COPILOT_MANUALS
env var (colon-separated directory list); .md/.txt files are ingested the
same way. Chunking splits on markdown headings, then paragraphs, targeting
~900 characters per chunk so citations always point at a specific section.
"""
from __future__ import annotations
import os, re
from pathlib import Path
from .retrieval import Chunk

DEFAULT_DIR = Path(__file__).resolve().parents[1] / "manuals"
MAX_CHUNK_CHARS = 900

def _chunk_section(doc_id, title, section, body) -> list[Chunk]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks, buf = [], ""
    for p in paras:
        if len(buf) + len(p) + 1 <= MAX_CHUNK_CHARS:
            buf = f"{buf}\n{p}" if buf else p
        else:
            if buf: chunks.append(Chunk(doc_id, title, section, buf))
            buf = p[:MAX_CHUNK_CHARS] if len(p) > MAX_CHUNK_CHARS else p
    if buf: chunks.append(Chunk(doc_id, title, section, buf))
    return chunks

def chunk_markdown(doc_id: str, text: str) -> list[Chunk]:
    lines = text.splitlines()
    title = doc_id
    sections = []  # (section, [lines])
    cur_name, cur = "Introduction", []
    for ln in lines:
        if ln.startswith("# "):
            title = ln[2:].strip()
        elif ln.startswith("## "):
            if cur: sections.append((cur_name, cur))
            cur_name, cur = ln[3:].strip(), []
        else:
            cur.append(ln)
    if cur: sections.append((cur_name, cur))
    chunks = []
    for name, body_lines in sections:
        body = "\n".join(body_lines).strip()
        if body:
            chunks.extend(_chunk_section(doc_id, title, name, body))
    return chunks

def load_corpus(extra_dirs=None) -> list[Chunk]:
    dirs = [DEFAULT_DIR]
    env = os.environ.get("NAUTILUS_COPILOT_MANUALS", "")
    if env:
        dirs += [Path(p) for p in env.split(os.pathsep) if p]
    if extra_dirs:
        dirs += [Path(p) for p in extra_dirs]
    chunks = []
    for d in dirs:
        if not d.is_dir(): continue
        for f in sorted(d.glob("*.md")) + sorted(d.glob("*.txt")):
            chunks.extend(chunk_markdown(f.stem, f.read_text(encoding="utf-8", errors="ignore")))
    return chunks
