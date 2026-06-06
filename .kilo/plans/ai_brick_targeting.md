# План доработки AI: прицеливание в блоки (Brick Targeting)

## 1. Текущее состояние (после коммита bf3dd56)

### ✅ Выполнено

| # | Компонент | Статус | Коммит |
|---|-----------|--------|--------|
| 1 | `TrajectoryEvaluator` — найден в мёртвом коде, починен | ✅ | `f24b7f2` |
| 2 | `predict_after_bounce_trajectory` — исправлена сигнатура вызова | ✅ | `f24b7f2` |
| 3 | `TrajectoryEvaluator` подключён к AI (замена статической формулы) | ✅ | `f24b7f2` |
| 4 | `learning_analysis.py` удалён (мёртвый дубль LearningSystem) | ✅ | `6b6c83b` |
| 5 | `RandomForestClassifier`: реальные метки (не random), факторы накапливаются | ✅ | `6b6c83b` |
| 6 | `_load_ml_model` / `_save_ml_model` (joblib вместо JSON) | ✅ | `6b6c83b` |
| 7 | `predict_success_probability()` — ML для каждого candidate | ✅ | `6b6c83b` |
| 8 | `get_most_common_cluster_offset()` — KMeans в каждом раунде | ✅ | `6b6c83b` |
| 9 | brick_coordinates в GameState (матрица центров блоков) | ✅ | `50c4b9b` |
| 10 | Синхронизация brick_coordinates при разрушении блоков | ✅ | `50c4b9b` |
| 11 | Векторный расчёт: для каждого блока — целевой угол, для каждого paddle_cx — угол отскока | ✅ | `50c4b9b` |
| 12 | `_bounce_angle_for_position()` с учётом зон RED/CENTER/BLUE | ✅ | `50c4b9b` |
| 13 | Fallback `_fallback_brute_force()` при пустой матрице | ✅ | `50c4b9b` |
| 14 | Фильтрация по актуальным блокам (brick_coordinates автоматически обновляется) | ✅ | `bf3dd56` |
| 15 | Indentation error в game_loop_ai.py исправлен | ✅ | `07491ff` |

### ❌ Осталось

| # | Задача | Статус |
|---|--------|--------|
| 1 | `save_to_history()` — сохранение успешных offset'ов в LearningSystem | ⏳ |
| 2 | Очистка `AdaptiveTrajectoryGetter` (мёртвый код, дублирует TrajectoryPredictor) | ⏳ |
| 3 | Запуск игры и верификация: проверить что AI выбирает позицию, попадающую в блок | ⏳ |
| 4 | Проверить что joblib-модель сохраняется/загружается между сессиями | ⏳ |

### Детали по остатку

#### 1. `save_to_history()`
Сохранять результат позиционирования в `learning_data["position_preferences"]`:
```python
def save_position_result(landing_x, paddle_cx, bricks_hit, learning_system):
    key = f"pos_{landing_x:.0f}_{paddle_cx:.0f}"
    prefs = learning_system.learning_data.setdefault("position_preferences", {})
    prefs.setdefault(key, {"success_count": 0, "total_count": 0})
    prefs[key]["total_count"] += 1
    if bricks_hit > 0:
        prefs[key]["success_count"] += 1
    prefs[key]["success_rate"] = prefs[key]["success_count"] / prefs[key]["total_count"]
```

Вызывать из `game_loop_ai.py` после каждого `update_ai_paddle_movement`.

#### 2. Очистка `AdaptiveTrajectoryGetter`
Удалить класс `AdaptiveTrajectoryGetter` из `trajectory_evaluation.py`.
Его методы дублируются в `TrajectoryPredictor.get_optimized_trajectory()`.

## 2. Структура данных

```
GameState
├── ball_position: Point          # координаты мяча
├── ball_velocity: Point          # скорость мяча
├── paddle_position: Point        # позиция платформы
├── paddle_width: int             # ширина платформы (120)
├── remaining_bricks: List[Rect]  # Rect блоков (для симуляции)
├── brick_coordinates: List[Tuple[int,int]]  # центры блоков (для векторов)
├── ball_speed: int               # скорость мяча
└── ...остальные поля
```

## 3. Алгоритм выбора позиции (финальный)

```
1. Взять brick_coordinates из GameState (только актуальные блоки)
2. Для каждого блока (cx, cy) где cy < landing_y:
   a. dx = cx - landing_x
   b. dy = cy - paddle_top_y  
   c. target_angle = atan2(dx, dy) — угол от вертикали до блока
3. Для каждого candidate paddle_cx (landing ± 5..50px, шаг 10):
   a. offset = (landing_x - paddle_cx) / (paddle_width / 2)
   b. Определить зону (RED/CENTER/BLUE) по offset
   c. vel_x = f(zone, offset, ball_speed)
   d. vel_y = -ball_speed
   e. bounce_angle = atan2(vel_x, vel_y)
4. Выбрать paddle_cx с минимальным |target_angle - bounce_angle|
5. Учесть ML-вероятность и KMeans cluster bias
6. Fallback: статическая формула (landing ± offset_px)
```

## 4. Критерии готовности

1. ✅ TrajectoryEvaluator подключён к AI
2. ✅ RandomForestClassifier обучается на реальных данных
3. ✅ ML модель сохраняется через joblib
4. ✅ KMeans вызывается в каждом раунде
5. ✅ predict_success_probability() для каждого кандидата
6. ✅ brick_coordinates — актуальные центры блоков
7. ✅ Синхронизация при разрушении блоков
8. ✅ Векторный расчёт (угол до блока vs угол отскока)
9. ✅ Fallback при пустой матрице
10. ⏳ save_to_history()
11. ⏳ Очистка AdaptiveTrajectoryGetter
12. ⏳ Верификация: запуск и проверка попадания в блоки
