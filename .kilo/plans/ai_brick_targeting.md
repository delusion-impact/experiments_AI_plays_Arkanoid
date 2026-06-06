# План доработки AI: прицеливание в блоки (Brick Targeting)

## 1. Текущее состояние (после фикса f24b7f2)

**Что работает:**
- `TrajectoryEvaluator` в `ai/trajectory/trajectory_evaluation.py` — найден в мёртвом коде, починен и подключён
- `find_optimal_bounce_position()` — перебирает 11 кандидатов (landing ± 50px, шаг 10), выбирает позицию с максимальным попаданием в блоки
- Интегрирован в `game_loop_ai.py:update_ai_paddle_movement()` — заменяет статическую формулу
- Fallback на статическую формулу если оптимизатор не находит попаданий

**Что осталось:**
- Обучение на истории пока не реализовано (save_to_history)
- Система кластеризации KMeans работает, но только для логирования метрик, не влияет на принятие решений
- RandomForestClassifier мёртв (никогда не обучается из-за guards)
- Матрица координат блоков не используется (перебор позиций, а не векторов)

## 2. Результат анализа документации TRAJECTORY_CLUSTERING_AND_METRICS.md

### 2.1. Существующие модули

| Компонент | Статус | Описание |
|-----------|--------|----------|
| `LearningSystem` (learning_core.py) | ✅ Работает | 872 строки, монолит. Собирает паттерны, кластеризует KMeans |
| `KMeans.cluster_trajectories()` | ✅ Работает | Но вызывается ТОЛЬКО для логирования метрик, не влияет на геймплей |
| `_create_trajectory_pattern_key()` | ✅ Работает | Квантует первые 3 точки траектории /20 |
| `_calculate_cluster_diversity()` | ✅ Работает | Энтропийная метрика разнообразия кластеров |
| `LazyLearningSystem` | ✅ Работает | Синглтон, ленивая загрузка LearningSystem |
| `TrajectoryEvaluator` (trajectory_evaluation.py) | ✅ **Починен** | Был мёртв 2 месяца, подлючён к AI в f24b7f2 |
| `RandomForestClassifier` | ❌ **Сломан** | Никогда не обучается из-за guards, модель не сериализуется в JSON |
| `_train_success_prediction_model()` | ❌ **Сломан** | `if len(factors) < 1: return` — факторов всегда < 1 |
| `learning_analysis.py` | ❌ **Мёртвый дубль** | Дублирует методы LearningSystem, никем не вызван |
| `AdaptiveTrajectoryGetter` | ❌ **Мёртвый код** | Можно удалить |
| `success_prediction_model` | ❌ **Всегда None** | Не сериализуется через JSON (бинарный объект sklearn) |

### 2.2. Почему RandomForestClassifier не работает

1. **Условие обучения**: метод `_train_success_prediction_model()` вызывается каждые 100 итераций (`total_learning_iterations % 100 == 0`).
2. **Guard**: `if len(factors) < 1: return` — factors это `learning_data.get("success_factors", {})`, который содержит 4 ключа (ball_speed, bricks_remaining, paddle_distance, prediction_confidence). `len(factors)` возвращает 4, а НЕ `< 1`, так что guard НЕ срабатывает.
3. **Реальная проблема**: Код обучения ожидает `factors` как список чисел, но получает словарь. Метод пытается итерировать `for factor_name, factor_data in factors.items()`, что работает для словаря. Но затем `X.append([factor_value])` где `factor_value` берётся как среднее `factor_data["factor_values"]` — это может работать, но данных недостаточно для осмысленного обучения.
4. **JSON-сериализация**: `success_prediction_model` (RandomForest) сохраняется в JSON. Scikit-learn модели — бинарные объекты, не сериализуемые в JSON. После каждой загрузки модель — None.

**Вывод**: RandomForestClassifier в текущем виде не восстанавливается. Для работающего ML нужно:
- Использовать `joblib.dump/load` вместо JSON для модели
- Или полностью переписать обучение с накоплением достаточного количества примеров

### 2.3. Почему кластеризация не влияет на геймплей

`cluster_trajectories()` вызывается ТОЛЬКО в:
- `get_learning_progress()` — для вывода метрик в HUD
- `_print_ml_system_metrics()` — для логирования (если DEBUG)

Нигде в логике принятия решений (target calculation, paddle positioning) кластеризация не используется. Паттерны траекторий записываются, но никогда не читаются для оптимизации позиции.

## 3. Уточнённый план реализации (с учётом анализа)

### Шаг 1: ✅ Использовать TrajectoryEvaluator (ВЫПОЛНЕНО в f24b7f2)

- `predict_after_bounce_trajectory` вызывается с правильным signature
- `find_optimal_bounce_position` перебирает 11 кандидатов и выбирает лучший
- Заменяет статическую формулу в `update_ai_paddle_movement`
- Fallback на статическую формулу при отсутствии попаданий

### Шаг 2: Использовать матрицу координат блоков (вместо перебора)

Сейчас: перебор 11 фиксированных позиций (landing ± 50, шаг 10).
Нужно: для каждого блока вычислить вектор от landing до центра блока, выбрать блок с минимальным углом расхождения между вектором и траекторией отскока.

```python
def find_best_brick_target(
    landing_x: float, bricks: List[pygame.Rect],
    ball_vel_x: float, paddle_width: int
) -> Optional[float]:
    """
    Вместо перебора 11 позиций — вычисление идеального offset для каждого блока.
    
    Для каждого блока:
    1. Вычислить вектор от точки падения до центра блока: (dx, dy)
    2. Вычислить угол вектора: angle_target = atan2(dy, dx)
    3. Для paddle_center_x = landing_x ± offset_px:
       - Вычислить vel_x = int(offset * speed) (с учётом зон)
       - Вычислить угол отскока: angle_bounce = atan2(vel_y, vel_x)
    4. Выбрать offset, минимизирующий |angle_target - angle_bounce|
    """
    best_brick = None
    best_offset = None
    best_angle_diff = float("inf")
    
    for brick in bricks:
        brick_cx = brick.centerx
        brick_cy = brick.centery
        dx = brick_cx - landing_x
        dy = brick_cy - paddle_top_y
        target_angle = math.atan2(-dx, -dy)  # угол от вертикали
        
        # Перебираем offset_px от 5 до 50
        for offset_px in range(5, 51, 5):
            if ball_vel_x >= 0:
                paddle_cx = landing_x - offset_px
            else:
                paddle_cx = landing_x + offset_px
            paddle_cx = max(half, min(SCREEN_WIDTH - half, paddle_cx))
            
            # Вычисляем vel_x для этой позиции
            offset = (landing_x - paddle_cx) / (paddle_width / 2)
            # ... зонная логика ...
            angle_diff = abs(target_angle - bounce_angle)
            if angle_diff < best_angle_diff:
                best_angle_diff = angle_diff
                best_offset = offset_px
                best_brick = brick
    
    return landing_x + (best_offset if ball_vel_x < 0 else -best_offset)
```

**Преимущества:**
- Вместо 11 симуляций → O(n_bricks × n_offsets) ≈ 5×50 = 250 вычислений углов
- Не требует симуляции полной траектории для каждого кандидата
- Можно предварительно отфильтровать блоки (только доступные, только в направлении отскока)

### Шаг 3: Обучение на истории

Сейчас: в LearningSystem уже собираются `trajectory_patterns` и `success_factors`, но не используются для оптимизации позиционирования.

```python
def get_best_historical_offset(
    landing_x: float, ball_vel_x: float,
    remaining_bricks: List[pygame.Rect], learning_system
) -> Optional[float]:
    """Ищет в истории лучший offset для похожей ситуации."""
    key = _make_brick_layout_key(remaining_bricks)
    if key not in learning_system.learning_data.get("position_preferences", {}):
        return None
    entry = learning_system.learning_data["position_preferences"][key]
    if entry["success_rate"] > 0.6:
        return entry["best_offset"]
    return None
```

### Шаг 4: Починка RandomForestClassifier

1. Заменить JSON-сериализацию на `joblib.dump/load` для ML-модели
2. Исправить накопление факторов в `_train_success_prediction_model`
3. Увеличить порог обучения: не 100 итераций, а накопление N примеров

### Шаг 5: Использовать реальные центры блоков из генератора уровня

Проверить, сохраняет ли генератор уровня (`game/game_loop_physics_bricks.py` или аналогичный) координаты блоков в структурированном виде. Если нет — добавить.

```python
# game/game_config.py (предлагаемое добавление)
BRICK_POSITIONS: List[Tuple[int, int]] = []  # заполняется при генерации уровня

# При каждом разрушении блока:
BRICK_POSITIONS = [pos for pos in BRICK_POSITIONS if not brick_rect.collidepoint(pos)]
```

### Шаг 6: Очистка мёртвого кода

- Удалить `ai/trajectory/trajectory_evaluation.py`? **НЕТ** — теперь используется.
- Удалить `ai/learning/learning_analysis.py`? **ДА** — дублирует LearningSystem.
- Удалить `AdaptiveTrajectoryGetter`? **ДА** — его методы уже есть в TrajectoryPredictor.

## 4. Тесты

### 4.1. Модульные тесты для TrajectoryEvaluator

```python
def test_find_optimal_bounce_position_with_bricks():
    """Оптимизатор выбирает позицию, попадающую в блок"""
    evaluator = TrajectoryEvaluator()
    gs = create_test_game_state_with_bricks()
    inter_pt = Point(400, 532)
    result = evaluator.find_optimal_bounce_position(inter_pt, gs, predictor)
    assert result is not None
    assert result != 400  # должен выбрать позицию со смещением

def test_find_optimal_bounce_position_no_bricks():
    """Без блоков — возвращает raw intersection.x"""
    evaluator = TrajectoryEvaluator()
    gs = create_test_game_state_no_bricks()
    inter_pt = Point(400, 532)
    result = evaluator.find_optimal_bounce_position(inter_pt, gs, predictor)
    assert result == 400

def test_evaluate_trajectory_hits_brick():
    """Проверить что evaluate_trajectory_effectiveness считает попадания"""
    evaluator = TrajectoryEvaluator()
    trajectory = [Point(300, 100)]  # точка внутри блока
    bricks = [pygame.Rect(280, 90, 60, 20)]
    score = evaluator.evaluate_trajectory_effectiveness(trajectory, bricks)
    assert score == 1
```

### 4.2. Интеграционные тесты

```python
def test_ai_uses_optimizer_in_game_logic():
    """Проверить, что AI вызывает оптимизатор при should_move=True"""
    ...

def test_optimizer_fallback_on_empty_bricks():
    """Проверить fallback при отсутствии блоков"""
    ...
```

## 5. Критерии готовности

1. ✅ TrajectoryEvaluator подключён к AI и используется в `update_ai_paddle_movement`
2. [ ] Матрица координат блоков используется вместо перебора 11 позиций
3. [ ] История обучения сохраняется и используется для выбора позиции
4. [ ] RandomForestClassifier обучен и влияет на решения (опционально)
5. [ ] Все тесты проходят
6. [ ] Нет регрессии: базовое поведение AI не сломано
