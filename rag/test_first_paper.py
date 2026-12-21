import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pymupdf4llm
from FlagEmbedding import BGEM3FlagModel


# === PATH CONFIGURATION ===
# Anchor all paths to this file's location so the script works from any directory
BASE_DIR = Path(__file__).resolve().parent.parent
PAPERS_DIR = BASE_DIR / "papers"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


# === MARKDOWN CLEANING & SECTION-AWARE CHUNKING ===
def clean_markdown(md_text: str) -> str:
    """Remove OCR figure labels, superscript HTML tags, and stray page numbers."""
    # Drop text blocks extracted inside figures (often noisy axis labels)
    text = re.sub(
        r"<!--\s*Start of picture text\s*-->.*?<!--\s*End of picture text\s*-->",
        "",
        md_text,
        flags=re.DOTALL,
    )
    # Strip <sup>...</sup> tags while keeping inner text readable (e.g. e<sup>-</sup> -> e-)
    text = re.sub(r"</?sup>", "", text)
    # Drop isolated 1-to-3 digit page numbers surrounded by blank lines
    text = re.sub(r"\n{2,}\s*\d{1,3}\s*\n{2,}", "\n\n", text)
    # Collapse excessive blank lines into a standard paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_by_sections(md_text: str, max_chars: int = 1800) -> list[str]:
    """Split Markdown by headings (H1 to H4), packing whole paragraphs up to max_chars."""
    # Split right before any Markdown heading of level 1 to 4 (multiline mode)
    parts = re.split(r"(?m)^(?=#{1,4}\s+)", md_text)
    chunks: list[str] = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        lines = part.splitlines()
        # Separate heading from body so it can be repeated as context if split
        if re.match(r"^#{1,4}\s+", lines[0]):
            heading = lines[0].strip()
            body = "\n".join(lines[1:]).strip()
        else:
            heading = ""
            body = part

        # Skip empty heading-only blocks
        if not body:
            continue

        # Keep the entire section together when it already fits within max_chars
        if len(part) <= max_chars:
            chunks.append(part)
            continue

        # Otherwise pack whole paragraphs to avoid breaking sentences or tables
        paragraphs = [p.strip() for p in re.split(r"\n\n+", body) if p.strip()]
        current = heading

        for para in paragraphs:
            candidate = f"{current}\n\n{para}".strip() if current else para
            if len(candidate) <= max_chars:
                current = candidate
            else:
                # Flush current chunk only if it contains actual body content
                if current and current != heading:
                    chunks.append(current)
                # Restart with the section heading so the next chunk keeps its context
                current = f"{heading}\n\n{para}".strip() if heading else para

        if current and current != heading:
            chunks.append(current)

    return chunks


# === SELECT FIRST PDF ===
pdf_files = sorted(PAPERS_DIR.glob("*.pdf"))
if not pdf_files:
    raise FileNotFoundError(f"No PDF found in {PAPERS_DIR}")

pdf_path = pdf_files[0]
# Strip arXiv version suffix (e.g. "1809.06164v1" -> "1809.06164")
paper_id = pdf_path.stem.partition("v")[0]
print(f"Selected article: {pdf_path.name} (id: {paper_id})")

emb_path = DATA_DIR / f"{paper_id}_embeddings.npy"
chunks_path = DATA_DIR / f"{paper_id}_chunks.json"


# === LOAD EMBEDDING MODEL ===
# BGE-M3 handles technical English, long contexts (8192 tokens), and hybrid search.
# use_fp16=True halves memory usage and speeds up inference on compatible GPUs.
model = BGEM3FlagModel("BAAI/bge-m3", use_fp16=True)


# === LOAD CACHED DATA OR RUN INGESTION ===
if emb_path.exists() and chunks_path.exists():
    print("Loading cached embeddings and chunks from data/...")
    embeddings = np.load(emb_path)
    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
else:
    print("Converting PDF to Markdown and chunking...")
    md_text = clean_markdown(pymupdf4llm.to_markdown(str(pdf_path)))
    chunks = chunk_by_sections(md_text, max_chars=1800)
    print(f"Generated chunks: {len(chunks)}")

    print("Computing dense embeddings for chunks...")
    embeddings = model.encode(chunks)["dense_vecs"]

    # Store vectors in binary .npy format and text in aligned .json
    np.save(emb_path, embeddings)
    chunks_path.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved {emb_path.name} and {chunks_path.name}")


# === ENCODE QUERY & COMPUTE EXACT COSINE SIMILARITY ===
query = "What channeling efficiency and focusing region parameters are estimated from simulations for a 1 TeV electron beam?"
query_emb = model.encode([query])["dense_vecs"]

# L2-normalize rows defensively; keepdims=True preserves (N, 1) shape for broadcasting.
# Clamping with 1e-12 prevents NaN values if an all-zero vector ever occurs.
emb_norms = np.maximum(np.linalg.norm(embeddings, axis=1, keepdims=True), 1e-12)
q_norms = np.maximum(np.linalg.norm(query_emb, axis=1, keepdims=True), 1e-12)
emb_norm = embeddings / emb_norms
q_norm = query_emb / q_norms

# For unit vectors, the dot product equals exact cosine similarity.
# .ravel() converts the (N, 1) column result into a 1D array of shape (N,).
similarities = (emb_norm @ q_norm.T).ravel()

top_k = 5
# argsort orders ascending; [::-1] reverses to descending and [:top_k] keeps the best hits
top_indices = np.argsort(similarities)[::-1][:top_k]


# === PRINT SUMMARY & TOP MATCHES ===
median_score = float(np.median(similarities))
print(
    f"\nScore -> min: {similarities.min():.4f} | "
    f"median: {median_score:.4f} | max: {similarities.max():.4f}"
)

for rank, idx in enumerate(top_indices, start=1):
    chunk_text = chunks[idx]
    print(
        f"\n--- #{idx} (rank {rank}, score={similarities[idx]:.4f}, len={len(chunk_text)} chars) ---"
    )
    print(chunk_text[:400])


# === DIAGNOSTIC PLOT ===
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

# Left panel: similarity score along document order (highlights where matches live)
top_set = set(top_indices.tolist())
colors = ["#DC2626" if i in top_set else "#2563EB" for i in range(len(similarities))]
ax1.bar(range(len(similarities)), similarities, color=colors, alpha=0.85)
ax1.axhline(median_score, color="#64748B", linestyle="--", label=f"Median ({median_score:.2f})")
ax1.set_title("Cosine similarity by chunk position")
ax1.set_xlabel("Chunk index")
ax1.set_ylabel("Cosine similarity")
ax1.set_ylim(max(0, similarities.min() - 0.05), min(1.0, similarities.max() + 0.05))
ax1.grid(True, axis="y", linestyle="--", alpha=0.3)
ax1.legend()

# Right panel: sorted similarity curve (shows separation above background noise)
sorted_scores = np.sort(similarities)[::-1]
ax2.plot(sorted_scores, marker="o", color="#1E293B", markersize=4)
ax2.scatter(range(top_k), sorted_scores[:top_k], color="#DC2626", s=60, zorder=3, label=f"Top {top_k}")
ax2.set_title("Ranked scores (gap over background)")
ax2.set_xlabel("Rank position")
ax2.set_ylabel("Cosine similarity")
ax2.grid(True, linestyle="--", alpha=0.3)
ax2.legend()

plot_path = DATA_DIR / f"{paper_id}_scores.png"
plt.tight_layout()
plt.savefig(plot_path, dpi=150)
print(f"\nPlot saved to: {plot_path}")