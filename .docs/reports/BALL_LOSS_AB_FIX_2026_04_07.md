# BALL LOST A/B Fix Notes (2026-04-07)

## Goal

Устранить сценарий потери мяча, когда AI формально "в цели", но мяч уходит мимо:

- `[BALL LOST] Мяч справа: offset=68px, расст. до цели=0px`
- `[BALL LOST] Мяч справа: offset=83px, расст. до цели=2px`

Это означает, что платформа доехала до устаревшей цели, а не до фактической точки падения.

## Changed Files

- `ai/strategy/paddle_movement_adaptive.py`
- `game/game_loop_physics_ball.py`

## Change 1: Final-Zone Live Target Recalculation

File: `ai/strategy/paddle_movement_adaptive.py`

### What was added

1. Константа:
   - `FINAL_INTERCEPT_DISTANCE_PX = 140`
2. В `_set_new_target(...)`:
   - вычисляется `in_final_intercept_zone` (мяч идет вниз и близко к платформе),
   - при уже установленной цели выполняется принудительный reset target, чтобы не удерживать устаревшую цель.
3. В `_handle_fixed_target(...)`:
   - в финальной зоне target пересчитывается каждый кадр (`final_zone_live_recalc`),
   - источник цели:
     - основной: `trajectory_predictor.predict_paddle_intersection(...)`,
     - fallback: `ball_position.x`, если предиктор недоступен.
4. Добавлены debug-теги для фильтрации A/B-эксперимента:
   - `[AB_FIX][FINAL ZONE][NEW TARGET]`
   - `[AB_FIX][FINAL ZONE][FIXED TARGET]`

### Why

Устранить рассинхрон "distance_to_optimal ~= 0" при большом реальном `offset` из-за поздней смены траектории (стенка/кирпич/погрешность предсказания в последних кадрах).

### Risk / Trade-off

В финальной зоне может увеличиться "дергание" платформы, потому что цель обновляется чаще.  
Это осознанный компромисс в пользу перехвата мяча.

## Change 2: Tunnel Detection Condition Tightening

File: `game/game_loop_physics_ball.py`

### What was changed

Старая эвристика `TUNNEL_DETECTED` была слишком широкой и давала много шумных срабатываний.

Новая проверка:

- `prev_bottom < paddle_top <= curr_bottom` (реальное пересечение top-плоскости платформы между кадрами),
- + горизонтальная близость:
  - `paddle.left - BALL_SIZE <= ball.centerx <= paddle.right + BALL_SIZE`

### Why

Чтобы диагностическая метрика туннелирования в A/B была чище и коррелировала с реальными проблемами коллизии, а не с положением мяча "где-то ниже".

## A/B Test Plan

### Variant A (baseline)

Текущая логика без этого фикса.

### Variant B (this fix)

Логика с `FINAL_INTERCEPT_DISTANCE_PX` + live-recalc + обновленный `TUNNEL_DETECTED`.

### Key Metrics

1. Частота событий `BALL LOST` с маленькой `расст. до цели` и большим `offset`:
   - `distance_to_optimal <= 5px AND abs(offset) > 60px`
2. Общая доля `BALL LOST` по правому/левому краю.
3. Успешность перехвата в последних 140px до платформы.
4. Количество `TUNNEL_DETECTED` (должно стать меньше и "чище").
5. Winrate / среднее число кирпичей до потери (как вторичные метрики).

### Log Filters for Variant B

- `[AB_FIX][FINAL ZONE][NEW TARGET]`
- `[AB_FIX][FINAL ZONE][FIXED TARGET]`
- `BALL LOST`
- `TUNNEL_DETECTED`

## Expected Outcome

Снижение числа потерь с шаблоном "distance_to_optimal ~ 0, но offset большой",  
особенно на скоростях мяча `vel_y >= 20`.
