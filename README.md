# channeling-assistant

A tool to query scientific papers on particle channeling in crystals
and extract experimental parameters with traceable references.

**Status:** early development. No working features yet.

## Why
Experimental parameters (crystal, beam energy, bending radius,
undulator period) are scattered across many papers and slow to compare.

## Roadmap
- [ ] Download and catalogue papers from arXiv
- [ ] REST API (FastAPI) with PostgreSQL
- [ ] Docker Compose setup
- [ ] Parameter extraction with an LLM
- [ ] Question answering with citations (RAG)
- [ ] Evaluation on a hand-labelled question set
- [ ] MCP server
- [ ] Deployment on AWS

## Data
Papers come from arXiv. PDFs are not stored in this repository.