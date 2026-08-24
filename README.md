# Know-Sys: Knowledge Discovery System

> **See the shape of knowledge.** A system that transforms document collections into interactive visual maps, revealing hidden connections and enabling innovation discovery.

## Why This Matters

Traditional databases answer questions you already know to ask. But visualization of semantic space lets you:

- 🔍 **Notice clusters** you didn't expect
- 🌉 **Find bridges** between disciplines  
- 🕳️ **Spot gaps** where innovation might live

Those "adjacent possible" regions — where ideas from different domains nearly touch — are often where breakthroughs happen.

## What It Does

```
┌─────────────────────────────────────────────────────────────────┐
│                     📄 Documents                                 │
│         (Markdown, articles, research notes)                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  🧠 Semantic Embeddings                          │
│            (1536-dim vectors via OpenAI)                        │
│                    Stored in pgvector                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              🗺️ UMAP Dimensionality Reduction                    │
│          (1536D → 2D coordinates preserving meaning)            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                 🎨 Interactive Visualization                     │
│     (Sigma.js WebGL canvas with pan/zoom/click exploration)     │
└─────────────────────────────────────────────────────────────────┘
```

## Current Features

| Component | Status | Description |
|-----------|--------|-------------|
| 📚 Document Ingestion | ✅ | Markdown processing with intelligent chunking |
| 🧠 Vector Embeddings | ✅ | OpenAI embeddings stored in pgvector (PostgreSQL) |
| 🗺️ UMAP Coordinates | ✅ | 2D projection preserving semantic relationships |
| 🔗 Similarity Edges | ✅ | K-nearest neighbor connections between chunks |
| 🔌 REST API | ✅ | FastAPI backend serving nodes, edges, and stats |
| 🎨 Interactive Canvas | ✅ | Sigma.js frontend with WebGL rendering |

## Quick Start

### Prerequisites

- Python 3.12+
- PostgreSQL with pgvector extension (running on port 5433)
- [uv](https://docs.astral.sh/uv/) package manager

### 1. Install Dependencies

```bash
uv sync --frozen
```

### 2. Start the Database

```bash
cd docker
docker compose up -d
```

### 3. Run the API Server

```bash
uv run uvicorn api.main:app --reload --port 8001
```

### 4. Open the Visualization

Navigate to [http://127.0.0.1:8001](http://127.0.0.1:8001) in your browser.

## Project Structure

```
know-sys/
├── api/                    # FastAPI REST backend
│   ├── main.py            # API endpoints
│   ├── models.py          # Pydantic schemas
│   └── database.py        # Database utilities
│
├── frontend/              # Browser visualization
│   ├── index.html         # Main page
│   ├── app.js             # Sigma.js graph logic
│   └── styles.css         # Dark theme styling
│
├── rag/                   # RAG pipeline
│   ├── embedding_service.py
│   ├── markdown_processor.py
│   ├── vector_store.py
│   └── rag_system.py
│
├── visual/                # Visualization pipeline
│   ├── umap_reducer.py    # Dimensionality reduction
│   ├── coordinate_store.py # Store 2D coordinates
│   ├── edge_calculator.py  # K-NN similarity edges
│   └── db_schema.py       # Database schema
│
├── docker/                # Docker configuration
│   └── docker-compose.yml # pgvector PostgreSQL
│
└── docs/                  # Documentation
    ├── knowledge_discovery_system.md
    └── visualization_plan.md
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/nodes` | Paginated list of documents with 2D coordinates |
| `GET /api/nodes/{id}` | Single document with full content + neighbors |
| `GET /api/edges` | Similarity connections between documents |
| `GET /api/stats` | Visualization statistics |
| `GET /api/search?q=` | Text search across documents |
| `GET /api/health` | Health check |

Interactive API docs available at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)

## Development

```bash
make check     # THE gate: ruff format --check + 80 tests
make fix       # apply the formatter and the autofixable lint rules
make lint      # ruff check      (37 findings, not yet gating)
make typecheck # pyright         (107 errors, not yet gating)
make test-db   # the 8 data-quality checks that need a populated pgvector
```

CI runs `make check` and so does the `guard.py ci` pre-push hook, so what fails
here fails there. `lint` and `typecheck` are named exclusions with counted
baselines rather than silent omissions — see the Makefile for the numbers and
why they are staged.

## Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Database** | PostgreSQL + pgvector | Vector storage & similarity search |
| **Embeddings** | OpenAI text-embedding-3-small | 1536-dim semantic vectors |
| **Dimensionality Reduction** | UMAP | Preserve structure in 2D |
| **Backend** | FastAPI + Uvicorn | REST API |
| **Frontend** | Sigma.js + Graphology | WebGL graph visualization |

## Future Directions

- 🔍 **Semantic search overlays** — Highlight chunks similar to a query
- 🏷️ **Cluster labeling** — Automatic topic discovery
- ⏱️ **Time-based animations** — Watch knowledge evolve
- 📝 **Personal annotations** — Add your own insights
- 🕸️ **Entity extraction** — Build knowledge graphs from text
- 🌉 **Bridge detection** — Find concepts connecting distant clusters

## Performance

The current system handles:
- **29K+ nodes** rendered smoothly with WebGL
- **145K+ edges** for similarity connections
- Interactive pan/zoom/click with no lag

## License

MIT

---

*Built to enhance opportunities for identifying and realizing innovations through visual exploration of knowledge.*
