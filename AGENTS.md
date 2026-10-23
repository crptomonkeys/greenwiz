# Greenwiz Repository Guidelines

This file supplements the workspace guide at `../AGENTS.md` with repo-specific instructions.

## Project Overview
- `greenwiz` is a Discord bot focused on NFT tipping and moderation, with WAX chain integration.
- Primary package code lives in `greenwiz/`.
- Tests live in `tests/`.
- Runtime static data and JSON files live under `greenwiz/res/`.

## Runtime Architecture
- Entry points:
  - `greenwiz/__main__.py` (script entry)
  - `greenwiz/bot.py` (`Bot` setup, session/redis lifecycle, cog loading)
- Cogs:
  - Active cogs are in `greenwiz/cogs/`.
  - Every `greenwiz/cogs/*.py` file is auto-loaded during startup via path globbing in `Bot.setup_hook`.
  - Treat `greenwiz/inactive_cogs/` as out-of-scope unless explicitly requested.
- WAX integration:
  - Core chain logic is in `greenwiz/wax_chain/wax_util.py` (`WaxConnection`).
  - Contract action builders are in `greenwiz/wax_chain/wax_contracts/`.
  - Collection/account config is in `greenwiz/wax_chain/collection_config.py`.
  - Address validation and special-name handling are in `greenwiz/wax_chain/wax_addresses.py`.
- Persistence:
  - Redis-backed storage is abstracted through `greenwiz/utils/storage.py`.
  - Prefer `StorageManager` methods over direct Redis calls inside cogs.

## Development Workflow
- Install deps: `uv sync` (or `uv sync --dev`).
- Run bot locally from repo root:
  - `(cd greenwiz && uv run --locked python __main__.py)`
- Test:
  - `uv run pytest`
  - Targeted: `uv run pytest tests/wax_chain/test_wax_util.py`
- Lint:
  - `uv run ruff check .`

## Code Patterns to Follow
- Reuse existing bot abstractions:
  - New cogs should inherit `MetaCog` (`greenwiz/utils/meta_cog.py`).
  - Background loops should use `tasks.loop(...)`, start in `__init__`, and cancel in `cog_unload`.
- For WAX chain features:
  - Route transactions through `WaxConnection` methods (`transfer_assets`, `create_claimlink`, etc.).
  - Keep endpoint-failover behavior in `wax_util.py`; avoid duplicating raw RPC retry logic in cogs.
  - Use collection settings from `collection_config` instead of hardcoding guild/channel/account values.
- For settings and secrets:
  - Non-secret defaults belong in `greenwiz/utils/settings.py`.
  - Secrets must come from env vars or `settings_priv.py` (local/private), never committed.
- For wallet/account data:
  - Validate addresses with `is_valid_wax_address(...)` before use.
  - Normalize and sanitize untrusted chain/API payload fields before processing.

## Testing Notes
- Keep tests in `tests/**/test_*.py`.
- Existing test style includes:
  - Importing package modules via `sys.path` insertion to `greenwiz/`.
  - Fakes for HTTP sessions/responses when testing chain failover behavior.
- For new behavior changes, add regression tests in the same change.
- When touching endpoint failover or chain parsing, add tests that simulate partial endpoint failure.

## Repo-Specific Cautions
- Runtime cog and resource paths are relative to the working directory; start the bot from `greenwiz/`.
- The uv build backend includes ignored files unless `source-exclude` excludes them; retain the private-file exclusions in `pyproject.toml`.
- When changing Upland date parsing, preserve the legacy UTC boundaries recorded in `tests/cogs/fixtures/upland_date_cases.json`; dateparser defaults differ.
- Do not manually maintain a hardcoded list of active cogs; startup loads all files in `greenwiz/cogs/`.
- Be careful with large JSON assets in `greenwiz/res/`; avoid noisy reformat-only diffs.
- This repo has existing non-trivial legacy modules; prefer incremental changes over broad rewrites.
- Preserve current command UX and channel announcement patterns unless the task requests behavior changes.

## Current Feature-Specific Config (WAX Mining Raffle)
- Mining raffle settings are configured in `greenwiz/utils/settings.py`:
  - `MINE_RAFFLE_LAND_IDS` (comma-separated env var)
  - `MINE_RAFFLE_WINDOW_SECONDS`
  - `MINE_RAFFLE_INTERVAL_SECONDS`
  - `MINE_RAFFLE_ACTION_ACCOUNT`
  - `MINE_RAFFLE_ACTION_NAME`
  - `MINE_RAFFLE_COLLECTION`
- Cog path: `greenwiz/cogs/mine_raffle.py`
- Chain action query helper: `WaxConnection.get_hyperion_actions(...)` in `greenwiz/wax_chain/wax_util.py`
