# Setauket

Local, cross-harness context storage for coding agents. One ASGI process serves a Streamable HTTP MCP endpoint (`/mcp`) and a read-only browser (`/`).

**Scope.** Setauket stores **session history and durable decisions**, and nothing else. Agent-to-agent messaging is [Clothesline](https://github.com/kplawver/clothesline) on port 19004. Do not add presence, conversations, or message delivery here. Each service keeps its own copy of the `harnesses`/`agents`/`projects` tables on purpose, so neither depends on the other.

## Layout

| Path | What |
|---|---|
| `src/setauket/identity.py` | Harness/agent/project schema and registration. Duplicated in Clothesline by design. |
| `src/setauket/storage.py` | Sessions, turns, summaries, memories, chunks, FTS, vector indexes, and job queue. |
| `src/setauket/models.py` | Pinned local embedding and summarization models. |
| `src/setauket/worker.py` | Background embedding and catch-up archival. |
| `src/setauket/app.py` | MCP tools and read-only browser routes. |
| `src/setauket/cli.py` | `serve`, `setup`, `status`, `doctor`, `backup`, `rebuild-index`, `import-*`, `capture-*`. |
| `scripts/split_legacy_db.py` | One-shot migration from the old combined Clothesline database. Not on the CLI. |
| `.agents/skills/` | Generic `.agents` standard. Each entry is a symlink into the plugin's `skills/`. |
| `plugins/setauket/` | One bundle for hook-capable harnesses. Holds the Claude Code plugin manifest (`.claude-plugin/`), the Codex plugin manifest (`.codex-plugin/` + `codex/hooks.json`), Devin (`devin/hooks.v1.json`) and Copilot CLI (`copilot/hooks.json`) hook configs, the real Oh My Pi extension and OpenCode plugin files, the real skill files, `.mcp.json`, and an `agents.md` fragment Tallmadge composes into `~/.agents/agents.md`. |
| `plugins/setauket/.tallmadge-plugin/plugin.json` | Maps each harness to its hook file or extension so `clpr` delivers the right one. Every path must be a real file inside the plugin: Tallmadge copies only that directory. |
| `integrations/omp/` | Oh My Pi package. Its extension and `skills/` entries are symlinks into the plugin. |
| `integrations/opencode/` | Symlink to the OpenCode plugin (`setauket.ts`). Users copy or symlink it into `.opencode/plugins/`. |
| `integrations/cline/` | Cline plugin package (`setauket.ts` + `package.json`). Its `skills/` entry is a symlink into the plugin. |

The links run from `.agents/` and the integrations into the plugin, not the reverse, because `claude plugin validate --strict` treats a symlinked plugin component as a warning it will not follow. One copy of the text serves all readers.

## Ground rules

- **Loopback only.** `Config` rejects any host that is not `127.0.0.1`, `::1`, or `localhost`. Keep it that way; the service is unauthenticated.
- **Capturing is attributed, not authenticated.** Never describe a harness or agent name as proof of identity.
- **Retention is explicit.** Raw turns live three days past the last turn, then generated summaries — one per 25-turn segment — replace them in one transaction. Summaries are lossy and must never be promoted into preferences on their own.
- **Captured and imported text is not a secret scanner.** Only visible user and assistant text is stored, and that text can still contain secrets.
- **A session reference is owned here.** Clothesline stores `conversations.session_id` opaquely and cannot validate it. Do not add validation there, and do not assume Clothesline can see these tables.
- **Nothing leaves the machine** except model downloads from Hugging Face and whatever the user explicitly imports from their own files.

## Change checklist

1. `uv run ruff check .`
2. `uv run pytest -q`
3. `claude plugin validate . --strict && claude plugin validate plugins/setauket --strict`
4. Database schema changes: bump `user_version` and add a migration, since `Store.__init__` gates on it. The schema is at version 3; v3 prunes sessions archived empty by older versions, v2 replaced the one-summary-per-session table with ordered per-segment summaries, and v1 databases migrate in place on first open.
5. Changing `pyproject.toml` dependencies means `uv lock`, and a lock change means the Homebrew tarball hash changes.
6. Adding a capture harness means all of: `CAPTURE_HARNESSES`/`CAPTURE_HARNESS_NAMES` in `identity.py`, an event row in `_ROLES` in `capture.py`, a `capture-<harness>` command (generated from the registry), a hook file or extension under `plugins/setauket/` or `integrations/`, and tests. Hooks and extensions shell out to the CLI; they never write to the database directly.