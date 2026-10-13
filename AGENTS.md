# AGENTS.md

Arkanoid game (pygame) with an ML-powered autopilot. Python 3.11+, Windows-first
(bat scripts, `pygame-ce` on Windows, `pygame` elsewhere). Docs are in Russian
(README.md, `.docs/docs/`).

## Setup & Run

- Setup: `uv sync --all-extras` (creates `.venv`), or `install_dependencies.bat`,
  or `pip install -e .[dev]`. A `uv.lock` exists; don't commit changes to it unless
  deps actually changed. Linters (black/isort/flake8/ruff/autopep8) are NOT in dev
  extras — install separately when needed.
- Game entrypoint: `python game/PyGameBall.py`. It sets `sys.dont_write_bytecode`
  and re-wraps stdout/stderr as UTF-8 on Windows — launch it to smoke-test changes,
  but note it opens a game window and runs forever (use a timeout / kill).
- Smoke-run side effects: the game creates `logs/` and overwrites
  `ai/models/ai_model.json` (tracked, 40k lines). Delete `logs/` and restore the
  model file (`git checkout HEAD -- ai/models/ai_model.json`) before committing,
  or they will pollute the diff.
- Headless smoke test: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy` env vars let
  the game run without a display.

## Tests

- Pytest config lives in `tests/pytest.ini` (not the repo root), so rootdir becomes
  `tests/`. `--strict-markers` is on; only the declared markers work:
  `slow, integration, unit, ai, game, utils`.
- Run all: `python -m pytest tests -v --tb=short`
- Single file: `python -m pytest tests/ai/test_game_state.py`
- Single test: `python -m pytest tests/game/test_game_config.py::TestGameConfig::test_ball_config`
- Most test modules `import pygame` at top level — pygame must be installed or
  collection errors out.
- Suite is fully green (541 tests); keep it that way.

## Lint / Format / Types

- `black` + `isort` + `flake8` via `.pre-commit-config.yaml`. **Line length is 79**
  everywhere (not black's default 88); isort uses the black profile.
- Real flake8 config is in `.flake8` (flake8 does NOT read `[tool.flake8]` from
  pyproject.toml — that section is dead). CLI flags like `--extend-ignore` OVERRIDE
  the file, so to check as the project does, just run `flake8` with no flags.
  E203/W503 are intentionally ignored (black formats slices that way);
  `game/PyGameBall.py` has intentional E402 (encoding setup before imports).
- Known debt: ~528 E501 (long Russian f-string log messages). Do NOT try
  `autopep8 --aggressive --aggressive` to fix them — it splits f-strings into
  PEP 701 syntax valid only on Python 3.12+ (project requires 3.11; black then
  can't even parse the files). Fix E501 manually per-line if touching a file.
- mypy is effectively broken by the environment: numpy 2.5.3 stubs use PEP 695
  `type` syntax (3.12+), and `[tool.mypy] python_version = "3.11"` cannot parse
  them; `follow_imports = "skip"` does not help (direct imports are always
  parsed). On Python 3.11 with an older numpy it would work. Don't "fix" this by
  raising mypy's python_version — that would allow 3.12+ syntax into the code.
  Under 3.13 mypy reports ~854 legacy errors (`disallow_untyped_defs` etc.).
- **pyright is the working typechecker**: run
  `python -m pyright --pythonpath .venv/Scripts/python.exe` (without the flag it
  doesn't see the venv and reports ~9 false "pygame could not be resolved").
  Expect 0 errors, 1 known warning (`reportUnsupportedDunderAll` in
  `ai/reaction_time_metrics.py`).
- Coverage (`.coveragerc`) intentionally omits `game/game_loop_*.py`, UI/rendering,
  and `utils/` — don't chase coverage there.

## Architecture gotchas

- `AIPlayer` (`ai/ai_player.py`) is a composition of ~18 mixins across `ai/` subpackages
  (`strategy/`, `targeting/`, `positioning/`, `trajectory/`, `metrics/`, `learning/`).
  Behavior is spread across mixin files — grep for the mixin, not just the main class.
- Game-loop code is split into many `game/game_loop_*.py` files behind facade modules
  (e.g. `game_loop_physics.py` re-exports from `game_loop_physics_ball/_bricks/...`).
- Ball speed has a **single source of truth**: `BALL_SPEED_DEFAULT/MIN/MAX` in
  `game/game_config.py`. Do not re-add speed settings to `settings.json` or AI code.
- Settings priority (highest first): env vars / CLI args → `game/settings.json` →
  code defaults in `game/game_config.py` / `game/config/settings_constants.py`.
  Env vars are prefixed `GAME_` (e.g. `GAME_MUSIC_ON_START`).
- For any filesystem path inside `ai/`, use `ai/platform_utils.get_ai_directory()` —
  duplicated local implementations previously broke model saving (v2.3.162).

## Logging rules (enforced by .gitignore)

- Logs and JSON may only be written to the root `logs/` directory. `*.log`/`*.json`
  inside `ai/` and `game/` are gitignored (exception: `ai/models/*.json`, the
  trained model).

## Existing agent instructions

- `.kilo/INSTRUCTIONS.md` defines the expected fix loop: change code → run the game
  with a timeout → check logs → commit after each successful iteration (max 5 loops).
  Follow it when doing bugfix sessions in this repo.
- `AUDIT_REPORT.md` and `.docs/docs/AI_ARCHITECTURE.md` explain the AI architecture
  in depth; README's changelog documents recent behavioral fixes — consult both
  before touching trajectory/aiming/loop-prevention logic.
