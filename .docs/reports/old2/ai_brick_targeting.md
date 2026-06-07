# План доработки AI: прицеливание в блоки (Brick Targeting)

## 1. Текущее состояние (после коммита 416e782)

### ✅ Всё выполнено

| # | Компонент | Статус | Коммит |
|---|-----------|--------|--------|
| 1 | `TrajectoryEvaluator` — найден в мёртвом коде, починен | ✅ | `f24b7f2` |
| 2 | `predict_after_bounce_trajectory` — исправлена сигнатура вызова | ✅ | `f24b7f2` |
| 3 | `TrajectoryEvaluator` подключён к AI (замена статической формулы) | ✅ | `f24b7f2` |
| 4 | `learning_analysis.py` удалён (мёртвый дубль LearningSystem) | ✅ | `6b6c83b` |
| 5 | `RandomForestClassifier`: реальные метки, факторы накапливаются | ✅ | `6b6c83b` |
| 6 | `_load_ml_model` / `_save_ml_model` (joblib вместо JSON) | ✅ | `6b6c83b` |
| 7 | `predict_success_probability()` — ML для каждого candidate | ✅ | `6b6c83b` |
| 8 | `get_most_common_cluster_offset()` — KMeans в каждом раунде | ✅ | `6b6c83b` |
| 9 | `brick_coordinates` в GameState (матрица центров блоков) | ✅ | `50c4b9b` |
| 10 | Синхронизация `brick_coordinates` при разрушении блоков | ✅ | `50c4b9b` |
| 11 | Векторный расчёт: угол до блока vs угол отскока (вместо перебора 11 позиций) | ✅ | `50c4b9b` |
| 12 | `_bounce_angle_for_position()` с учётом зон RED/CENTER/BLUE | ✅ | `50c4b9b` |
| 13 | Fallback `_fallback_brute_force()` при пустой матрице | ✅ | `50c4b9b` |
| 14 | Фильтрация по АКТУАЛЬНЫМ блокам (brick_coordinates авто-обновляется) | ✅ | `bf3dd56` |
| 15 | Indentation error в game_loop_ai.py исправлен | ✅ | `07491ff` |
| 16 | `save_to_history()` — уже реализован через `_update_position_preferences()` | ✅ | `416e782` |
| 17 | `AdaptiveTrajectoryGetter` — удалён (мёртвый код) | ✅ | `416e782` |

### Остаётся проверить (runtime verification)

1. Запустить игру — проверить что AI выбирает позицию, попадающую в блок
2. Проверить что joblib-модель сохраняется/загружается между сессиями
3. Проверить что `brick_coordinates` корректно синхронизируется при разрушении блоков
4. Проверить что `_bounce_angle_for_position()` с зонами работает как ожидается

## 2. Структура данных (финальная)

```
GameState
├── ball_position: Point              # координаты мяча
├── ball_velocity: Point              # скорость мяча
├── paddle_position: Point            # позиция платформы
├── paddle_width: int                 # ширина платформы (120)
├── remaining_bricks: List[Rect]      # Rect блоков (для симуляции)
├── brick_coordinates: List[Tuple[int,int]]  # центры блоков (для векторов)
├── ball_speed: int                   # скорость мяча
└── ...остальные поля
```

## 3. Финальный алгоритм выбора позиции

```
1. Взять brick_coordinates из GameState (только оставшиеся блоки)
2. Если матрица пуста — fallback _fallback_brute_force()
3. Для каждого блока (cx, cy) где cy < landing_y:
   a. dx = cx - landing_x
   b. dy = cy - paddle_top_y  
   c. target_angle = atan2(dx, -dy) — угол от вертикали до блока
4. Для каждого candidate paddle_cx (landing ± 5..50px, шаг 10):
   a. offset = (landing_x - paddle_cx) / (paddle_width / 2)
   b. Определить зону (RED/CENTER/BLUE) по offset
   c. vel_x = f(zone, offset, ball_speed)  — _bounce_angle_for_position()
   d. bounce_angle = atan2(vel_x, |vel_y|)
5. Выбрать paddle_cx с минимальным |target_angle - bounce_angle|
6. Учесть ML-вероятность (predict_success_probability) + KMeans cluster bias
7. Если не найдено — fallback на статическую формулу
```

## 4. Ключевые методы и их расположение

| Метод | Файл | Назначение |
|-------|------|------------|
| `find_optimal_bounce_position()` | `trajectory_evaluation.py:115` | Главная точка входа — выбор paddle_cx |
| `_bounce_angle_for_position()` | `trajectory_evaluation.py:73` | Расчёт угла отскока для paddle_cx (с зонами) |
| `_fallback_brute_force()` | `trajectory_evaluation.py:211` | Перебор 11 кандидатов (если нет brick_coordinates) |
| `predict_paddle_center()` | `trajectory_prediction.py:147` | Fallback: статическая формула AI |
| `predict_success_probability()` | `learning_core.py:462` | ML-оценка вероятности успеха |
| `get_most_common_cluster_offset()` | `learning_core.py:485` | KMeans bias |
| `_update_position_preferences()` | `learning_core.py:283` | save_to_history |
| `update_ai_paddle_movement()` | `game_loop_ai.py:117` | Главный метод AI — вызывает оптимизатор |

## 5. Все коммиты по теме

| Коммит | Описание |
|--------|----------|
| `f24b7f2` | TrajectoryEvaluator подключён к AI, сигнатура исправлена |
| `6b6c83b` | ML-интеграция: RandomForest, KMeans, joblib, brick filtering |
| `50c4b9b` | brick_coordinates матрица, векторный расчёт |
| `bf3dd56` | Убрана ball_vel_x фильтрация, все блоки из матрицы |
| `07491ff` | Исправление indentation error |
| `416e782` | Удалён AdaptiveTrajectoryGetter, save_to_history подтверждён |
