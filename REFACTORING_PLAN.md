# Project Refactoring Plan - File Splitting Analysis

## Summary
This document outlines the plan to split large files (>200 lines) into smaller, more maintainable modules.

---

## Files Requiring Split (by priority)

### CRITICAL - Over 1000 lines

#### 1. ai/strategy/paddle_movement.py (~1900+ lines, 1 class)
**Current Structure (общее):**
- Class: `PaddleMovementStrategy`
- Основные группы методов:
  - Инициализация и общие поля (`__init__`, `_clamp_paddle_position`, трекинг состояния)
  - Основное движение (`move_paddle_towards`, `_handle_normal_movement`)
  - Работа с зонами/адаптивной логикой (`_get_adaptive_early_zone_start`, `_set_new_target`, `_handle_fixed_target`, `_proactive_center_movement`)
  - Потеря мяча и fallback (`_handle_lost_ball`, `_fallback_movement`)
  - Предотвращение зацикливания (`_detect_loop_pattern`, `_change_strategy_if_looping`, `_apply_alternative_strategy`)
  - Плавность движения (`_detect_jitter`, `_calculate_smooth_movement`, `_update_smoothness_tracking`)
  - Валидация и вспомогательные функции (`_validate_state`, `_validate_movement`, `_get_adaptive_tolerance`, `_update_loop_tracking`)

**Сделано: разбиение на части по ~200 строк для удобства правок**
- `ai/strategy/paddle_movement_part1.py` … `paddle_movement_part10.py` — фрагменты исходного файла (~200 строк каждый).
- Редактировать части, затем выполнять слияние в один файл:
  - **Разбить заново:** `python utils/split_paddle_movement.py`
  - **Собрать из частей:** `python utils/merge_paddle_movement.py`

**План логического разбиения (по аналогии с game_loop_physics):**
- Создать новые модули:
  - `ai/strategy/paddle_movement_core.py`
    - `__init__`, базовые поля и атрибуты
    - `move_paddle_towards`
    - `_validate_state`, `_validate_movement`
    - `_clamp_paddle_position`, `_proactive_center_movement`
  - `ai/strategy/paddle_movement_adaptive.py`
    - `_get_adaptive_early_zone_start`
    - `_set_new_target`
    - `_handle_fixed_target`
    - Логика зон / работы с `ZoneHandler` и `TargetTracker`
  - `ai/strategy/paddle_movement_fallback.py`
    - `_handle_lost_ball`
    - `_fallback_movement`
    - `_detect_loop_pattern`, `_change_strategy_if_looping`, `_apply_alternative_strategy`
  - `ai/strategy/paddle_movement_validation.py`
    - `_detect_jitter`, `_calculate_smooth_movement`
    - `_update_smoothness_tracking`, `_update_loop_tracking`
    - `_get_adaptive_tolerance`

**Целевое состояние:**
- `ai/strategy/paddle_movement.py` становится фасадом:
  - Содержит только класс-обёртку `PaddleMovementStrategy`, собирающий поведение из подмодулей (через миксины или композицию).
  - Реэкспортирует `PaddleMovementStrategy` для обратной совместимости (`from ai.strategy.paddle_movement import PaddleMovementStrategy` остаётся валидным).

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
