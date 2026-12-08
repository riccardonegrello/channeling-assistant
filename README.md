# channeling-assistant

A tool to query scientific papers on particle channeling in crystals
and extract experimental parameters with traceable references.

**Status:** early development. Paper metadata is fetched from arXiv and served by a minimal FastAPI app.

## Why
Experimental parameters (crystal, beam energy, bending radius,
undulator period) are scattered across many papers and slow to compare.

## What works now
- `arxiv_parser.py` queries the arXiv API for a list of IDs, parses the Atom XML
  and stores the metadata in `arxiv_info_paper.json`, keyed by arXiv ID without version.
  Fields: id (with version), title, authors, abstract, published date,
  primary category, journal reference, DOI, PDF URL.
- `schemas.py` defines `PaperResponse`, a Pydantic model used as `response_model`,
  so every API response is validated against the documented schema.
- `main.py` is a FastAPI app. On request it checks `papers/` for PDFs
  whose metadata is missing, fetches only those, and returns the catalogue.
  Errors are returned as JSON (`{"error": ..., "path": ...}`).

### Endpoints
| Method | Path | Returns |
|---|---|---|
| GET | `/papers` (also `/`) | All papers, as JSON keyed by arXiv ID |
| GET | `/papers/{paper_id}` | One paper; the version suffix is ignored (`2405.11302v2` → `2405.11302`). 404 if unknown |
| GET | `/files/{filename}` | A local PDF from `papers/` |

### Run locally
```bash
pip install "fastapi[standard]"
# put arXiv PDFs in papers/, named <arxiv_id>v<version>.pdf
fastapi dev main.py
```
Interactive docs at http://127.0.0.1:8000/docs

## Roadmap
- [x] Fetch and catalogue paper metadata from arXiv
- [x] `GET /papers/{id}` with 404 for unknown papers
- [x] Response validation with Pydantic
- [ ] REST API (FastAPI) with PostgreSQL
- [ ] Docker Compose setup
- [ ] Parameter extraction with an LLM
- [ ] Question answering with citations (RAG)
- [ ] Evaluation on a hand-labelled question set
- [ ] MCP server
- [ ] Deployment on AWS

## Data
Papers come from arXiv. Metadata is CC0 and is included in this repository.
PDFs are not stored here: each one has its own license.
Missing metadata is fetched in one batched request, and already catalogued
papers are never re-requested, following the
[arXiv terms of use](https://info.arxiv.org/help/api/tou.html).
