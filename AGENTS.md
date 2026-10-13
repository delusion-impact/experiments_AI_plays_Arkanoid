# AGENTS.md

Arkanoid game (pygame) with an ML-powered autopilot. Python 3.11+, Windows-first
(bat scripts, `pygame-ce` on Windows, `pygame` elsewhere). Docs are in Russian
(README.md, `.docs/docs/`).

## Setup & Run

- No `.venv` exists after clone. Setup: `install_dependencies.bat`, or
  `pip install -e .[dev]` (pytest/mypy/pyright are dev extras). A `uv.lock` exists
  but the project is normally driven with pip.
- Game entrypoint: `python game/PyGameBall.py`. It sets `sys.dont_write_bytecode`
  and re-wraps stdout/stderr as UTF-8 on Windows — launch it to smoke-test changes,
  but note it opens a game window and runs forever (use a timeout).

## Tests

- Pytest config lives in `tests/pytest.ini` (not the repo root), so rootdir becomes
  `tests/`. `--strict-markers` is on; only the declared markers work:
  `slow, integration, unit, ai, game, utils`.
- Run all: `python -m pytest tests -v --tb=short`
- Single file: `python -m pytest tests/ai/test_game_state.py`
- Single test: `python -m pytest tests/game/test_game_config.py::TestGameConfig::test_ball_config`
- Most test modules `import pygame` at top level — pygame must be installed or
  collection errors out.
- **Known pre-existing failure:** `tests/game/test_game_config.py::test_ball_config`
  asserts `BALL_SPEED_DEFAULT == 30` while `game/game_config.py` defines `10`.
  Do not "fix" it by changing `game_config.py` without checking the README —
  ball speed was deliberately consolidated there.

## Lint / Format / Types

- `black` + `isort` + `flake8` via `.pre-commit-config.yaml`. **Line length is 79**
  everywhere (not black's default 88); isort uses the black profile.
- mypy (pyproject) excludes `tests/`, `utils/`, `ai/analysis/`; pyright covers only
  `ai/` and `game/` in `basic` mode with many reports disabled. Both target
  Python 3.11.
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
