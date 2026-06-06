# План доработки AI: прицеливание в блоки (Brick Targeting)

## 1. Текущее состояние (после коммита 6b6c83b)

### ✅ Что сделано

| Компонент | Статус | Коммит |
|-----------|--------|--------|
| `TrajectoryEvaluator` подключён к AI | ✅ Работает | `f24b7f2` |
| `predict_after_bounce_trajectory` сигнатура исправлена | ✅ Работает | `f24b7f2` |
| `learning_analysis.py` удалён (мёртвый дубль) | ✅ Удалён | `6b6c83b` |
| `RandomForestClassifier` — реальное обучение (не random) | ✅ Исправлен | `6b6c83b` |
| `RandomForestClassifier` — `_load_ml_model` / `_save_ml_model` (joblib) | ✅ Исправлен | `6b6c83b` |
| `predict_success_probability()` — ML-оценка каждого кандидата | ✅ Добавлен | `6b6c83b` |
| `get_most_common_cluster_offset()` — KMeans в каждом раунде | ✅ Добавлен | `6b6c83b` |
| Фильтрация блоков по направлению отскока (ball_vel_x) | ✅ Добавлена | `6b6c83b` |
| ML-вероятность + KMeans bias в scoring TrajectoryEvaluator | ✅ Добавлен | `6b6c83b` |

### ❌ Осталось

| Компонент | Статус | Причина |
|-----------|--------|---------|
| Матрица координат блоков в генераторе уровня | ⏳ Не сделано | Нужно найти/добавить в `game_loop_physics_bricks.py` |
| Векторный расчёт (угол до блока vs угол отскока) | ⏳ Не сделано | Вместо перебора 11 позиций |
| History save для успешных offset'ов | ⏳ Не сделано | save_to_history() |
| `save_model()` в конце каждого раунда (JSON + joblib) | ❌ Частично | _save_ml_model() вызывается, но не при каждом action |
| Очистка `AdaptiveTrajectoryGetter` (дубль) | ⏳ Не сделано | `trajectory_evaluation.py:117-149` |

## 2. Структура матрицы координат блоков

```python
# Хранится в game_state или отдельном модуле
BRICK_COORDINATES: List[Tuple[int, int]] = []  # центры блоков

# Заполняется при генерации уровня (напр. game_loop_physics_bricks.py)
# bricks_rects = create_brick_layout()
# BRICK_COORDINATES = [(r.centerx, r.centery) for r in bricks_rects]

# При разрушении блока:
# BRICK_COORDINATES = [(x, y) for (x, y) in BRICK_COORDINATES
#                      if not destroyed_brick_rect.collidepoint(x, y)]
```

Матрица передаётся в `TrajectoryEvaluator.find_optimal_bounce_position()`.

## 3. Векторный расчёт (вместо перебора 11 позиций)

Для каждого блока из `BRICK_COORDINATES`:
1. Вектор от RED DOT до центра блока: `dx = brick_cx - landing_x`, `dy = brick_cy - paddle_top_y`
2. Целевой угол: `target_angle = atan2(dx, dy)` (от вертикали)
3. Для каждого candidate paddle_center_x:
   - Вычислить `offset = (landing_x - paddle_cx) / (paddle_width / 2)`
   - Вычислить `vel_x = int(offset * speed)` (с учётом зон → PADDLE_ZONE_OUTER_K / CENTER_K)
   - Угол отскока: `bounce_angle = atan2(vel_x, vel_y)` (vel_y = -speed)
4. Расхождение: `delta = abs(target_angle - bounce_angle)`
5. Выбрать candidate с минимальным delta

**Фильтрация (обязательно):**
- Только блоки в направлении отскока: `dx * direction > 0` где `direction = sign(ball_vel_x)`
- Только блоки с `dy > 0` (ниже точки отскока — после потолка)

**Преимущества:**
- O(n_bricks × n_candidates) вместо O(n_bricks × trajectory_length × n_candidates)
- Не требует полной симуляции траектории для каждого candidate (только расчёт угла)
- Легко комбинируется с ML и KMeans

## 4. Обучение: save_to_history

```python
def save_position_result(
    landing_x: float, paddle_cx: float, bricks_hit: int,
    learning_system, game_state
):
    """Сохраняет результат позиционирования в историю обучения."""
    key = f"pos_{landing_x:.0f}_{paddle_cx:.0f}"
    learning_system.learning_data.setdefault("position_preferences", {})
    prefs = learning_system.learning_data["position_preferences"]
    if key not in prefs:
        prefs[key] = {"success_count": 0, "total_count": 0}
    prefs[key]["total_count"] += 1
    if bricks_hit > 0:
        prefs[key]["success_count"] += 1
    total = prefs[key]["total_count"]
    succ = prefs[key]["success_count"]
    prefs[key]["success_rate"] = succ / total
```

## 5. Критерии готовности

1. ✅ TrajectoryEvaluator подключён к AI и используется в каждом раунде
2. ✅ RandomForestClassifier обучается на реальных данных (не random labels)
3. ✅ ML модель сохраняется/загружается через joblib (не теряется в JSON)
4. ✅ KMeans.get_most_common_cluster_offset() вызывается в каждом раунде
5. ✅ predict_success_probability() вызывается для каждого кандидата
6. ✅ Фильтрация блоков по направлению отскока
7. ⏳ Матрица координат блоков в генераторе уровня
8. ⏳ Векторный расчёт (угол до блока) вместо перебора 11 позиций
9. ⏳ save_to_history() для успешных offset'ов
10. ⏳ Очистка мёртвого кода (AdaptiveTrajectoryGetter)
