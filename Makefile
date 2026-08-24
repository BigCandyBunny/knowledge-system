# Gate targets — knowledge-system.
#
# `check` is THE gate: ci.yml runs it, and so does the `guard.py ci` pre-push
# hook via [ci] gate in .claude/guard.toml. One list, two callers.
#
# --frozen everywhere, matching CI's `uv sync --frozen`. Without it `uv run`
# resolves afresh and the same command can answer differently on two machines.
# Dev tools live in [dependency-groups], which `uv sync` installs by default —
# no --extra flag, and none should be added.
.PHONY: check fmt lint typecheck test test-db fix

check: fmt test

# --- the gate's parts ------------------------------------------------------

fmt:
	uv run --frozen ruff format --check .

# 80 tests across visual/ and api/. See test-db below for what is left out.
test:
	uv run --frozen pytest --ignore=visual/test_visualization.py

# --- named exclusions, not silence -----------------------------------------
#
# `lint` and `typecheck` are NOT in `check` yet, and the reason is a number
# rather than a shrug. Measured 2026-08-24, after the formatting pass and
# `ruff check --fix` that made this repo gateable (64 findings -> 37):
#
#   ruff check    34 findings — 8 BLE001, 8 DTZ005, 8 RUF059, 4 DTZ001,
#                 3 EXE001, and a tail
#   pyright      107 errors — 66 reportOptionalSubscript and 19
#                 reportOptionalMemberAccess, almost all of them
#                 `cursor.fetchone()` results used without a None check
#
# The first pass measured 37, including 3 F821 undefined-name. All three were
# in visual/testing_nomic.py, which could not run at all — it imported `nomic`
# and `psycopg2` (neither a dependency; this repo uses psycopg v3) and read
# three constants defined nowhere. That file was deleted rather than linted
# into silence, which is where 37 became 34.
#
# When these go green they join `check` — and the numbers above are what "went
# green" has to beat.
lint:
	uv run --frozen ruff check .

typecheck:
	uv run --frozen pyright

# visual/test_visualization.py (8 tests) is NOT in `check`. It is not a unit
# test suite: it is a data-quality validator that asserts against a populated
# pgvector database — "no NULL embeddings", "vector consistency", row counts.
# Against the empty database a runner would provide it passes vacuously or
# fails on missing tables, so gating on it would measure nothing. It runs
# against a real instance: `docker compose -f docker/docker-compose.yml up -d`.
test-db:
	uv run --frozen pytest visual/test_visualization.py

# `fmt` above CHECKS rather than rewrites: the gate must be a question, not an
# action, or CI and the pre-push hook disagree about what they tested.
fix:
	uv run --frozen ruff format .
	uv run --frozen ruff check --fix .
