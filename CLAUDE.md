@~/.claude/house/python.md        uv-only, ruff/pyright/pytest, style, the silent-success bug class
@~/.claude/house/git.md           commit format, never mention AI, README sync
@~/.claude/house/verification.md  evidence before assertions
@~/.claude/house/sdd.md           sprint specs
@~/.claude/house/enforcement.md   the hooks behind .claude/guard.toml
@~/.claude/house/ci.md            the gate contract

# knowledge-system

## 1. What this repo is

Know-Sys: turns a document collection into an interactive visual map of its semantic space
(embeddings, pgvector, UMAP coordinates, a small API and frontend). `README.md` is the full account.

## 2. Layout and commands

`rag/` embeddings and the vector store · `visual/` UMAP reduction, coordinates and edges · `api/` the
service · `frontend/` static client · root scripts (`build_vectordb.py`, `query.py`, `main.py`).
Tests sit beside the code as `test_*.py`.

```bash
make check     # THE gate: ruff format --check + pytest; CI and the pre-push hook run this
make test-db   # visual/test_visualization.py, against a populated pgvector instance only
make fix       # apply the formatting the gate checks for
```

The default branch is `master`.

## 3. Deviations from the house rules

> overrides `house/python.md`: `ruff check` and `pyright` are not in the gate. Counted baselines,
> measured 2026-08-24 and recorded in the `Makefile`: 34 ruff findings, 107 pyright errors. They
> join `check` when they reach zero; a new one is yours.

> `visual/test_visualization.py` is outside the gate: it validates a populated database and passes
> vacuously against an empty one.
