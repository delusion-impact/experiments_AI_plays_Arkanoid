# Project Refactoring Plan - File Splitting Analysis

## Summary
This document outlines the plan to split large files (>200 lines) into smaller, more maintainable modules.

---

## Files Requiring Split (by priority)

### CRITICAL - Over 1000 lines

#### 1. game/game_loop_physics.py (2058 lines, 14 functions)
**Current Structure:**
- Lines 49-190: `update_ball_physics()`
- Lines 191-368: `check_paddle_collisions()`
- Lines 369-566: `handle_paddle_top_bounce()`
- Lines 567-637: `handle_ball_stuck()`
- Lines 638-732: `check_brick_collisions()`
- Lines 733-957: `handle_ball_loss()`
- Lines 958-1011: `set_random_ball_angle()`
- Lines 1012-1223: `handle_game_restart_training()`
- Lines 1224-1368: `handle_paddle_side_collision()`
- Lines 1369-1515: `handle_all_lives_lost_after_ball_loss()`
- Lines 1516-1609: `apply_restart_result()`
- Lines 1610-1627: `position_ball_on_paddle()`
- Lines 1628-1716: `handle_victory_check()`
- Lines 1717+: `process_ball_physics_and_collisions()`

**Recommended Split:**
- `game/physics/ball_physics.py` - Basic ball movement and paddle collision (~400 lines)
- `game/physics/brick_collisions.py` - Brick collision detection (~300 lines)  
- `game/physics/game_state.py` - Lives, ball loss, restart logic (~500 lines)
- `game/physics/main_physics.py` - Main processing function (~300 lines)

---

#### 2. ai/strategy/paddle_movement.py (1697+ lines, 1 class + 22 functions)
**Current Structure:**
- Class: `PaddleMovementStrategy`
- Methods: __init__, _get_adaptive_early_zone_start, _detect_brick_bounce, move_paddle_towards, etc.

**Сделано: разбиение на части по ~200 строк для удобства правок**
- `ai/strategy/paddle_movement_part1.py` … `paddle_movement_part10.py` — фрагменты исходного файла (~200 строк каждый).
- Редактировать части, затем выполнять слияние в один файл:
  - **Разбить заново:** `python utils/split_paddle_movement.py`
  - **Собрать из частей:** `python utils/merge_paddle_movement.py`

**Recommended Split (альтернатива — логические модули):**
- `ai/strategy/paddle_movement_core.py` - Core movement logic (~500 lines)
- `ai/strategy/paddle_movement_adaptive.py` - Adaptive movement strategies (~500 lines)
- `ai/strategy/paddle_movement_fallback.py` - Fallback and loop detection (~500 lines)
- `ai/strategy/paddle_movement_validation.py` - Validation and smoothing (~400 lines)

---

### HIGH PRIORITY - 600-1000 lines

#### 3. ai/learning_system.py (965 lines, 1 class + 28 functions)
**Recommended Split:**
- `ai/learning/learning_core.py` - Core learning logic (~350 lines)
- `ai/learning/learning_analysis.py` - Trajectory analysis and clustering (~350 lines)
- `ai/learning/learning_interface.py` - User prompts and recommendations (~300 lines)

---

#### 4. ai/trajectory_predictor.py (853 lines, 1 class + 16 functions)
**Recommended Split:**
- `ai/trajectory/trajectory_prediction.py` - Main prediction logic (~400 lines)
- `ai/trajectory/trajectory_bounce.py` - Bounce and intersection calculations (~250 lines)
- `ai/trajectory/trajectory_cache.py` - Caching mechanisms (~200 lines)

---

#### 5. ai/performance_logger.py (791 lines)
**Recommended Split:**
- `ai/performance/logging_core.py` - Core logging functionality (~400 lines)
- `ai/performance/logging_analytics.py` - Analytics and reporting (~400 lines)

---

#### 6. ai/ai_player_targeting.py (725 lines)
**Recommended Split:**
- `ai/targeting/targeting_main.py` - Main targeting logic (~350 lines)
- `ai/targeting/targeting_calculation.py` - Target calculations (~400 lines)

---

#### 7. ai/targeting/position_calculator.py (712 lines)
**Recommended Split:**
- `ai/targeting/position_calculations.py` - Position calculations (~350 lines)
- `ai/targeting/position_optimization.py` - Position optimization (~350 lines)

---

### MEDIUM PRIORITY - 400-600 lines

#### 8. ai/ai_player_target_calculation.py (679 lines)
**Recommended Split:**
- `ai/targeting/target_calculation.py` (~350 lines)
- `ai/targeting/target_fallback.py` (~350 lines)

---

#### 9. ai/reaction_time_metrics.py (679 lines)
**Recommended Split:**
- `ai/metrics/reaction_metrics.py` (~350 lines)
- `ai/metrics/performance_metrics.py` (~350 lines)

---

#### 10. game/settings.py (658 lines)
**Recommended Split:**
- `game/config/game_settings.py` (~350 lines)
- `game/config/level_settings.py` (~350 lines)

---

#### 11. ai/ai_player.py (615 lines)
**Note:** This is the main AI player class that combines all mixins. Consider keeping but organizing imports better.

---

#### 12. ai/ai_player_positioning.py (598 lines)
**Recommended Split:**
- `ai/positioning/positioning_main.py` (~300 lines)
- `ai/positioning/positioning_optimization.py` (~300 lines)

---

### LOWER PRIORITY - Already acceptable or needs minor work

The following files are within acceptable range (<400 lines) or already split:
- ai/ai_player_movement_core_part1.py (441 lines) - OK
- game/PyGameBall.py (423 lines) - OK
- ai/ai_player_position_optimization_part2.py (395 lines) - OK  
- ai/ai_player_position_optimization_part1.py (391 lines) - OK
- ai/analysis/analyze_performance_degradation.py (377 lines) - OK
- ai/ai_player_match_processing.py (359 lines) - OK
- game/game_loop_initialization.py (341 lines) - OK

---

## Implementation Notes

1. **Backward Compatibility**: When splitting files, maintain imports in original files that re-export from new locations
2. **Testing**: Ensure all tests pass after each split
3. **Gradual Approach**: Split one module at a time, test, then proceed

## Example Import Forwarding

```python
# Original file: ai/learning_system.py
# New structure: ai/learning/learning_core.py

# In ai/learning_system.py:
from ai.learning.learning_core import LearningSystem as _LearningSystem

class LearningSystem(_LearningSystem):
    """Backward compatibility wrapper."""
    pass
```

---

## Directory Structure After Refactoring

```
game/
├── game_loop_physics.py (main, imports from submodules)
├── physics/
│   ├── __init__.py
│   ├── ball_physics.py
│   ├── brick_collisions.py
│   ├── game_state.py
│   └── main_physics.py
├── config/
│   ├── __init__.py
│   ├── game_settings.py
│   └── level_settings.py
...

ai/
├── learning/
│   ├── __init__.py
│   ├── learning_core.py
│   ├── learning_analysis.py
│   └── learning_interface.py
├── trajectory/
│   ├── __init__.py
│   ├── trajectory_prediction.py
│   ├── trajectory_bounce.py
│   └── trajectory_cache.py
├── performance/
│   ├── __init__.py
│   ├── logging_core.py
│   └── logging_analytics.py
├── metrics/
│   ├── __init__.py
│   ├── reaction_metrics.py
│   └── performance_metrics.py
├── positioning/
│   ├── __init__.py
│   ├── positioning_main.py
│   └── positioning_optimization.py
...
```
